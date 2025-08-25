#!/bin/zsh

source .venv/bin/activate

machine=8
shelf=5
carrier=35
distance="(3,10)"
tag=6

for nnn in {1..5}; do
  if [ $nnn -eq 9 ]; then
    continue
  fi
  file=data/$(printf "%d-%d-%d-%d-%03d.json" $machine $shelf $carrier $tag $nnn)

  for mmm in {0..1}; do
    output=logs/$(printf "%d-%d-%d-%d-%03d-%03d.json" $machine $shelf $carrier $tag $nnn $mmm)
    if [[ -f "$file" ]]; then
      echo "已存在 ${file}，使用 --data 模式运行 seed=${mmm}"
      python src/simple-controller/main.py --data "$file" --seed $mmm --logs "$output"
    else
      echo "文件 ${file} 不存在，生成数据 seed=${nnn}"
      python src/simple-controller/main.py \
        --machine $machine \
        --shelf $shelf \
        --carrier $carrier \
        --distance "$distance" \
        --tag $tag \
        --save "$file" \
        --seed $nnn \
        --logs "$output"
    fi
  done
done
