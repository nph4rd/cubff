// Copyright 2024 Google LLC
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

#include "compositionality.h"

#include <zlib.h>

#include <cstdlib>
#include <cstring>
#include <vector>

namespace {

size_t Compress(const uint8_t* data, size_t len) {
  uLongf dest_len = compressBound(len);
  std::vector<uint8_t> out(dest_len);
  int rc = compress2(out.data(), &dest_len, data, len, Z_BEST_COMPRESSION);
  if (rc != Z_OK) {
    fprintf(stderr, "zlib compress failed: %d\n", rc);
    std::exit(1);
  }
  return dest_len;
}

size_t CompressConcat2(const uint8_t* a, size_t la, const uint8_t* b,
                       size_t lb) {
  std::vector<uint8_t> buf(la + lb);
  std::memcpy(buf.data(), a, la);
  std::memcpy(buf.data() + la, b, lb);
  return Compress(buf.data(), buf.size());
}

size_t CompressConcat3(const uint8_t* a, size_t la, const uint8_t* b, size_t lb,
                       const uint8_t* c, size_t lc) {
  std::vector<uint8_t> buf(la + lb + lc);
  std::memcpy(buf.data(), a, la);
  std::memcpy(buf.data() + la, b, lb);
  std::memcpy(buf.data() + la + lb, c, lc);
  return Compress(buf.data(), buf.size());
}

}  // namespace

CompositionalityLogger::CompositionalityLogger(const std::string& path,
                                               size_t sample_interval)
    : sample_interval_(sample_interval == 0 ? 1 : sample_interval) {
  file_ = std::fopen(path.c_str(), "w");
  if (!file_) {
    fprintf(stderr, "could not open compositionality log %s\n", path.c_str());
    std::exit(1);
  }
  std::fprintf(file_,
               "interaction_number,K_childA,K_childA_given_A,K_childA_given_B,"
               "K_childA_given_AB,K_childB,K_childB_given_A,K_childB_given_B,"
               "K_childB_given_AB\n");
}

CompositionalityLogger::~CompositionalityLogger() {
  if (file_) std::fclose(file_);
}

void CompositionalityLogger::LogInteraction(size_t interaction_number,
                                            const uint8_t* parent_a,
                                            const uint8_t* parent_b,
                                            const uint8_t* child_a,
                                            const uint8_t* child_b,
                                            size_t tape_size) {
  size_t K_parent_a = Compress(parent_a, tape_size);
  size_t K_parent_b = Compress(parent_b, tape_size);
  size_t K_parent_ab =
      CompressConcat2(parent_a, tape_size, parent_b, tape_size);

  size_t K_child_a = Compress(child_a, tape_size);
  long long K_child_a_given_A = (long long)CompressConcat2(parent_a, tape_size,
                                                           child_a, tape_size) -
                                (long long)K_parent_a;
  long long K_child_a_given_B = (long long)CompressConcat2(parent_b, tape_size,
                                                           child_a, tape_size) -
                                (long long)K_parent_b;
  long long K_child_a_given_AB =
      (long long)CompressConcat3(parent_a, tape_size, parent_b, tape_size,
                                 child_a, tape_size) -
      (long long)K_parent_ab;

  size_t K_child_b = Compress(child_b, tape_size);
  long long K_child_b_given_A = (long long)CompressConcat2(parent_a, tape_size,
                                                           child_b, tape_size) -
                                (long long)K_parent_a;
  long long K_child_b_given_B = (long long)CompressConcat2(parent_b, tape_size,
                                                           child_b, tape_size) -
                                (long long)K_parent_b;
  long long K_child_b_given_AB =
      (long long)CompressConcat3(parent_a, tape_size, parent_b, tape_size,
                                 child_b, tape_size) -
      (long long)K_parent_ab;

  std::fprintf(file_, "%zu,%zu,%lld,%lld,%lld,%zu,%lld,%lld,%lld\n",
               interaction_number, K_child_a, K_child_a_given_A,
               K_child_a_given_B, K_child_a_given_AB, K_child_b,
               K_child_b_given_A, K_child_b_given_B, K_child_b_given_AB);
}
