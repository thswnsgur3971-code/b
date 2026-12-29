#!/bin/sh
# 새 클라우드 컨테이너에서 한 번 실행:  sh /mnt/project-files/hwpx_kit/setup.sh
set -e
E=/tmp/hwpx_env; mkdir -p $E/node $HOME/.config/fontconfig
pip install -q --root-user-action=ignore python-hwpx==7.4.0 pypdfium2 pillow
[ -d $E/node/node_modules/@rhwp/core ] || npm i -s --prefix $E/node @rhwp/core@0.9.3
fc-list | grep -qi nanum || { apt-get install -y -qq fonts-nanum >/dev/null 2>&1 || { apt-get update -qq >/dev/null 2>&1; apt-get install -y -qq fonts-nanum >/dev/null; }; }
# 한컴·윈도우 글꼴 이름 → 나눔 글꼴로 대체(미리보기 전용)
python3 - <<'P'
import os
m={'NanumMyeongjo':['휴먼명조','함초롬바탕','바탕','한양신명조','HY신명조','신명 중명조'],
'NanumGothic':['함초롬돋움','맑은 고딕','HY헤드라인M','HYHeadLine M','한양중고딕','HY중고딕','중고딕','돋움','굴림','윤고딕 240']}
x='<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'+''.join(f'<alias binding="same"><family>{s}</family><prefer><family>{t}</family></prefer></alias>' for t,l in m.items() for s in l)+'</fontconfig>'
open(os.path.expanduser('~/.config/fontconfig/fonts.conf'),'w').write(x)
P
echo "hwpx 환경 준비 완료"
