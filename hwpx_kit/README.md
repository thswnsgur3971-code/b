# hwpx 작업 도구 (2026-12-29 구축·시험)
## 시작
    sh /mnt/project-files/hwpx_kit/setup.sh
    K=/mnt/project-files/hwpx_kit
## 명령 (원본 덮어쓰기 안 함)
    python $K/hw.py info|text|check F
    python $K/hw.py replace F OUT pairs.json      # [["원문","수정",예상건수]] 건수 다르면 저장 안 함. 본문·표·머리말·각주
    python $K/hw.py cell F OUT 표 행 열 "글"       # 번호는 text 출력의 t0[행,열]
    python $K/hw.py new spec.json OUT             # 예: test/spec.json (제목·□ㅇ-·각주·표 병합·그림·쪽나눔·머리말·쪽번호)
    python $K/hw.py convert F.hwp OUT.hwpx        # 출력되는 변환 누락 보고 확인
    python $K/hw.py diff A B
    python $K/hw.py render F OUTDIR [1,3-5]       # PNG 미리보기 → Read로 눈 확인
## 글자·문단 모양, 행 추가 등: python-hwpx API 직접 사용
    d=HwpxDocument.open(f); p=d.paragraphs[i]
    p.runs[0].set_format(color='#0000FF', letter_spacing=-5, bold=True); p.alignment='left'
    t=p.tables[0]; t.insert_rows(2,1); t.set_cell_text(3,1,'값',logical=True); t.merge_cells(1,0,2,0); t.set_column_widths([1,3,1])
    d.notes.add_footnote('…',paragraph=p); d.page.set_margins(left=5669); d.add_picture(bytes,'png',width_mm=80); d.save(out)
    d.styles.ensure_run / ensure_paragraph_format 로 새 글자·문단 모양 생성
    API 모르면 dir()·inspect.signature로 확인. 7.x는 save_to_path가 아니라 save().
## 실제 한글 확인 (PC 연결 필요)
- PC: %USERPROFILE%\muse-remote\hwpx_kit\hangul.ps1  (-Files "a;b" -Format PDF|HWPX -OutDir)
- Desktop Commander 또는 Remote Control로 powershell -ExecutionPolicy Bypass -File 실행 → PDF를 device_stage_files로 가져와 확인.
- 12/29에는 device_commit_files가 프로젝트 파일에 HTTP 403. 먼저 다시 시도. 안 되면 가상 내용 파일만 다른 경로 사용.
  회사 문서·내용은 공개 저장소(thswnsgur3971-code/b는 public)나 외부 서비스에 올리지 않는다.
- 열린 한글 창은 건드리지 않는다.
## 함정·한계
- 미리보기(rhwp 0.9.3, MIT)는 근사치. 글꼴을 나눔으로 대체하므로 줄바꿈·쪽수는 한글로 확정.
- python-hwpx 7.4.0(Apache-2.0)은 줄바꿈·쪽수 계산 안 함. 줄 맞춤·자간 계산은 1p_tool/src/layout.js 참고.
- 손대지 않은 부분은 그대로 보존, 수정 문단의 줄배치 캐시(linesegarray)는 라이브러리가 지움(XML 직접 수정 시엔 직접 지울 것).
- 구형 hwp: 읽기·렌더·hwpx 변환만. hwp로 되저장은 하지 않음. 배포용·암호 문서 불가(암호 hwpx는 별도 extra).
- 미시험: 차트·수식·도형·변경추적, 다구역, 암호, 문서보안(DRM), PC에서 .hwp 입력.
