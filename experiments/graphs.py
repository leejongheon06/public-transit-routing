"""Render standalone, scalable plots using the standard library."""
import csv
import math
from collections import Counter
from html import escape
from pathlib import Path
from summarize import OUT, summarize

PLOTS = OUT/"figures"
COLORS = ("#056787", "#b54b16", "#087d5a", "#725399")
NAMES = ("DFS", "Bellman–Ford형", "CSA")
ALGS = ("DFS","BF","CSA")


def read_csv(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


def figure(name, title, subtitle, labels, panels, foot):
    """Each panel is (axis title, series of (label, values), log-scale flag)."""
    width, height = 1060, 575
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
           '<title>'+escape(title)+'</title><rect width="100%" height="100%" fill="#fff"/>',
           '<g font-family="Noto Sans CJK KR,Apple SD Gothic Neo,Malgun Gothic,sans-serif" fill="#172e3c">']
    def text(x,y,value,size=14,anchor="start",bold=False):
        weight = 700 if bold else 400
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(value))}</text>')
    def line(x,y,x2,y2,color,stroke=1):
        svg.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{stroke}"/>')
    text(42,58,title,30,bold=True)
    text(42,94,subtitle,16)
    panel_width = (width-58)/len(panels)
    for idx,(axis,series,is_log) in enumerate(panels):
        left = 78 + idx*panel_width
        right = (idx+1)*panel_width + 12
        top, bottom = 218, 457
        text(left-32,147,axis,18,bold=True)
        legend = left-32
        for j,(label,values) in enumerate(series):
            line(legend,179,legend+22,179,COLORS[j],3)
            text(legend+28,184,label,14)
            legend += max(80,len(label)*12+53)
        peak = max(max(s[1]) for s in series)
        if is_log:
            low_exp = math.floor(math.log10(min(min(s[1]) for s in series)))
            high_exp = max(low_exp+1,math.ceil(math.log10(peak)))
            ticks = [10**k for k in range(low_exp,high_exp+1)]
            def y(value):
                return bottom-(bottom-top)*(math.log10(value)-low_exp)/(high_exp-low_exp)
        else:
            target = (peak or 1)/4
            base = 10**math.floor(math.log10(target))
            step = next(mult*base for mult in (1,2,2.5,5,10) if mult*base >= target)
            ticks = [i*step for i in range(math.ceil(peak/step)+1)]
            def y(value):
                return bottom-(bottom-top)*value/(ticks[-1] or 1)
        for tick in ticks:
            line(left,y(tick),right,y(tick),"#d8e3e9")
            text(left-9,y(tick)+5,f"{tick:g}",13,"end")
        xs = [left+25+i*(right-left-50)/max(1,len(labels)-1) for i in range(len(labels))]
        for x,label in zip(xs,labels):
            text(x,bottom+29,label,14,"middle")
        for j,(_,values) in enumerate(series):
            points = list(zip(xs,map(y,values)))
            # Conditions are categories; show dots when they have no ordinal progression.
            if name not in ("03-order","05-through","05-reachability"):
                for (x1,y1),(x2,y2) in zip(points,points[1:]):
                    line(x1,y1,x2,y2,COLORS[j],2.6)
            for x,yy in points:
                svg.append(f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="{5.8-j*.7}" fill="{COLORS[j]}" stroke="white" stroke-width="1.4"/>')
    line(40,516,width-40,516,"#cbd8df")
    text(42,549,foot,15)
    (PLOTS/(name+".svg")).write_text("".join(svg)+"</g></svg>")


def main():
    summarize()
    PLOTS.mkdir(exist_ok=True)
    tab = {(r["experiment"],r["level"],r["algorithm"]):r for r in read_csv("summary.csv")}
    def metric(exp,levels,col,div=1,algorithms=ALGS):
        return [(NAMES[ALGS.index(a)],[float(tab[exp,l,a][col])/div for l in levels]) for a in algorithms]
    common = "시간은 동일 질의 50회 반복의 실측 중앙값. DFS는 검사 12,000회 상한까지 사용한 시간과 작업량을 포함한다."
    for exp,file,title,levels in (
        ("scale","01-scale","시간표가 커질 때의 검색 비용",["8-40","12-80","30-500","60-2000","120-8000"]),
        ("fixed_v","01-fixed-stops","정류장 30개에서 운행기록 수만 바꾸면",["30-80","30-500","30-2000"]),
        ("fixed_m","01-fixed-rides","운행기록 500개에서 정류장 수만 바꾸면",["12-500","30-500","60-500"])):
        figure(file,title,"가로축은 정류장 수–운행기록 수. 각 조건은 시드 3개 × 질의 30개.",levels,[
            ("질의 시간 중앙값 (μs · 로그)",metric(exp,levels,"median_ns",1000),True),
            ("기록 검사 횟수 중앙값 (회 · 로그)",metric(exp,levels,"median_checks"),True)],common)
    levels = ["8-40","12-80","30-500","60-2000","120-8000"]
    figure("01-completion","규모별 DFS 완주율","각 조건의 서로 다른 시드·질의 조합 90개. 상한에 걸리면 도착 후보를 찾았어도 미완주로 센다.",levels,[
        ("최적해를 확정한 질의 (%)",[("DFS",[100*int(tab["scale",l,"DFS"]["completed"])/90 for l in levels])],False)],
        "가로축은 정류장 수–운행기록 수. Bellman–Ford형과 CSA는 다섯 조건에서 각각 90개 질의를 모두 완주했다.")
    figure("01-preprocessing","CSA의 정렬 시간과 질의 시간","정류장 수–운행기록 수를 늘리며 같은 시간표의 전처리와 검색을 분리했다.",levels,[
        ("시간 중앙값 (μs · 로그)",[
            ("정렬 준비",[float(tab["scale",l,"CSA"]["median_prep_ns"])/1000 for l in levels]),
            ("질의",[float(tab["scale",l,"CSA"]["median_ns"])/1000 for l in levels])],True),
        ("정렬 비교·질의 검사 횟수 (회 · 로그)",[
            ("정렬 비교",[float(tab["scale",l,"CSA"]["median_sort_comparisons"]) for l in levels]),
            ("질의 검사",[float(tab["scale",l,"CSA"]["median_checks"]) for l in levels])],True)],
        "정렬 준비에는 인덱스 할당·채우기·병합 정렬이 포함된다. 정렬한 인덱스는 이후 질의에서 재사용한다.")
    levels = ["1","2","3"]
    figure("02-branch","같은 40개 기록에서 경로 선택지를 늘리면","8개 정류장 · 연속 5구간 · 구간별 대체 운행 1, 2, 3개 · 08:00 출발",levels,[
        ("완성 경로 수 (개 · 로그)",[("DFS",metric("branch",levels,"median_paths")[0][1])],True),
        ("기록 검사 횟수 (회 · 로그)",metric("branch",levels,"median_checks"),True)],
        "연결에 쓰지 않은 기록은 단절된 두 정류장에 배치했다. 가로축은 구간별 대체 운행 수.")
    levels = ["ascending","shuffled","descending"]
    figure("03-order","같은 시간표를 읽는 순서의 영향","정류장 12개 · 운행기록 66개 · 순서만 바꾼 짝지은 비교",["오름차순","무작위","내림차순"],[
        ("BF 전체 순회 횟수 중앙값 (회)",metric("order",levels,"median_passes",algorithms=("BF",)),False),
        ("기록 검사 횟수 중앙값 (회)",metric("order",levels,"median_checks"),False)],
        "BF의 순회 횟수에는 갱신이 없어 종료한 마지막 순회가 포함된다. CSA는 입력을 정렬한 뒤 한 번 스캔한다.")
    repeat = {(r["Q"],r["algorithm"]):r for r in read_csv("repeated.csv")}
    levels = ["1","10","100","1000"]
    totals = [[float(repeat[l,a]["median_total_ns"])/1000 for l in levels] for a in ALGS]
    figure("04-repeat","시간표를 재사용할 때 전처리 비용의 변화","정류장 12개 · 기록 80개 · 시드별 동일 1,000개 요청에서 앞 Q개 사용",levels,[
        ("전처리 포함 총시간 (μs · 로그)",list(zip(NAMES,totals)),True),
        ("질의당 총비용 (μs)",[(n,[x/int(l) for x,l in zip(t,levels)]) for n,t in zip(NAMES,totals)],False)],
        "총시간 = 한 번 측정한 전처리 + 앞 Q개 질의시간의 합. 점은 시드 3개 × 반복 50회의 중앙값이다.")
    levels = ["adjacent","direct"]
    figure("05-through","같은 차량의 연속 탑승을 허용하면","같은 24대의 3구간 운행에서 인접 구간 72개와 직접 탑승 구간 144개를 비교했다.",["인접 구간","직접 탑승"],[
        ("질의 시간 중앙값 (μs)",metric("through",levels,"median_ns",1000),False),
        ("기록 검사 횟수 중앙값 (회)",metric("through",levels,"median_checks"),False)],
        "같은 차량의 중간 정차에는 환승 여유를 적용하지 않는다. 서로 다른 기록을 연결할 때는 3분을 적용한다.")
    counts = Counter(r["change"] for r in read_csv("through_pairs.csv"))
    figure("05-reachability","연속 탑승이 최소 도착시각을 바꾼 질의","동일한 90개 질의를 두 모델에서 짝지어 비교했다.",["새로 도달","더 일찍 도착","동일 도착","둘 다 도달 불가"],[
        ("질의 수 (건)",[("짝지은 질의",[counts[k] for k in ("new","earlier","same","unreachable")])],False)],
        "새로 도달한 질의는 인접 구간 모델에서 목적지에 갈 수 없었던 경우다.")
    levels = ["5","15","30"]
    figure("06-headway","같은 노선에서 배차 간격을 바꾸면","정류장 12개 · 4개 노선 양방향 · 동일 운행 시간대 · 가로축은 배차 간격(분)",levels,[
        ("질의 시간 중앙값 (μs · 로그)",metric("headway",levels,"median_ns",1000),True),
        ("기록 검사 횟수 중앙값 (회 · 로그)",metric("headway",levels,"median_checks"),True)],common)


if __name__ == "__main__":
    main()
