#!/bin/zsh

source .venv/bin/activate

machine=7
shelf=7
carrier=30
distance="(3,10)"
tag=7

for nnn in {17..18}; do
  file=data/$(printf "%d-%d-%d-%d-%03d.json" $machine $shelf $carrier $tag $nnn)

  output=logs/$(printf "%d-%d-%d-%d-%03d-check.json" $machine $shelf $carrier $tag $nnn)
  if [[ -f "$file" ]]; then
    echo "已存在 ${file}，使用 --data 模式运行 seed=${nnn}"
    python src/simple-controller/main.py --data "$file" --seed $nnn --logs "$output" --use-remote-server http://192.168.12.167:8000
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
      --logs "$output" \
      --use-remote-server http://192.168.12.167:8000
  fi
done
