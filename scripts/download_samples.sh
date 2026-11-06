#!/bin/sh
# Download the LLM generated HumanEval programs released by the EvalPlus
# authors (release v0.1.0) into data/samples_raw/.
set -e
cd "$(dirname "$0")/../data"
mkdir -p samples_raw
for m in gpt-4_temp_0.0 chatgpt_temp_0.0 starcoder_temp_0.2 codegen-16b_temp_0.2 \
         vicuna-13b_temp_0.2 santacoder_temp_0.2 incoder-6b_temp_0.2; do
  echo "downloading $m"
  curl -sSfL -o "samples_raw/$m.zip" \
    "https://github.com/evalplus/evalplus/releases/download/v0.1.0/$m.zip"
done
