# 서울교통공사_역별 일별 시간대별 승하차인원 정보(공공데이터포털 15048032, 2025년) 원본 CSV에서
# 올림픽공원 앞 두 역(5호선 올림픽공원(한국체대) 2556, 8호선 몽촌토성(평화의문) 2814)만 골라 저장한다.
# 사용: python extract_subway.py <원본 CSV> <출력 CSV> [역번호,역번호]
#   1~8호선(15048032): 기본값 2556(올림픽공원 5호선),2814(몽촌토성 8호선) / 9호선 2·3단계(15060424): 4135(한성백제),4136(올림픽공원 9호선)
import csv, io, sys
STATIONS = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else {"2556", "2814"}   # 9호선 파일은 4135,4136
src, dst = sys.argv[1], sys.argv[2]
with io.TextIOWrapper(open(src, "rb"), encoding="cp949", errors="strict") as f, open(dst, "w", encoding="cp949", newline="") as g:
    r = csv.reader(f); w = csv.writer(g)
    head = next(r); w.writerow(head); n = k = 0
    for row in r:
        n += 1
        if row[3] in STATIONS:
            w.writerow(row); k += 1
print(f"원본 {n:,}행 중 {k:,}행 저장 → {dst}")
