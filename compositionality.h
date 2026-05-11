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

#ifndef CUBFF_COMPOSITIONALITY_H_
#define CUBFF_COMPOSITIONALITY_H_

#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <string>

class CompositionalityLogger {
 public:
  CompositionalityLogger(const std::string& path, size_t sample_interval);
  ~CompositionalityLogger();

  CompositionalityLogger(const CompositionalityLogger&) = delete;
  CompositionalityLogger& operator=(const CompositionalityLogger&) = delete;

  size_t SampleInterval() const { return sample_interval_; }
  bool IsSampled(size_t interaction_number) const {
    return interaction_number % sample_interval_ == 0;
  }

  void LogInteraction(size_t interaction_number, const uint8_t* parent_a,
                      const uint8_t* parent_b, const uint8_t* child_a,
                      const uint8_t* child_b, size_t tape_size);

 private:
  FILE* file_ = nullptr;
  size_t sample_interval_;
};

#endif  // CUBFF_COMPOSITIONALITY_H_
