#!/bin/bash

# 输入文件夹路径和输出文件路径
input_dir="logs"    # 替换为包含 jsonl 文件的目录
output_file="merged_output.jsonl"

# 确保目标输出文件不存在
rm -f $output_file

# 遍历目录中的所有 jsonl 文件并拼接
for file in $input_dir/*.json; do
  cat "$file" >> $output_file
done

echo "合并完成，结果保存至 $output_file"