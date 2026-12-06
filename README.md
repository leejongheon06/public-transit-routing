# 대중교통 시간표에서 가장 일찍 도착하는 경로 찾기

고급알고리즘 개인프로젝트. C17로 작성한 DFS 완전탐색, Bellman–Ford형 반복 완화, Connection Scan Algorithm(CSA)을 같은 합성 버스·지하철 시간표와 질의에서 실행한다. 입력과 실행별 원본 측정값을 함께 제공한다.

[알고리즘 소스](routing/route.c) · [실험 그래프 PNG](results/figures/png) · [벡터 그래프 SVG](results/figures) · [집계표](results/summary.csv) · [실험 환경](results/environment.txt)

## 실행과 캡처

저장소를 GitHub Codespaces로 열고 루트 터미널에서 실행한다. Linux, C17 컴파일러, Make, Python 3.8 이상을 사용한다. 기본 실험과 SVG 생성에는 외부 패키지가 필요 없다.

```sh
make test          # 수업 예제, 경로 복원·경계 조건, 생성기 검사
make route-demo    # 08:00 출발 예시. 세 알고리즘의 환승 경로와 검사 횟수 출력
make experiment    # 데이터 생성 → C 벤치마크 → CSV 집계 → SVG 재생성
make graphs        # 이미 저장된 원자료로 집계와 SVG만 재생성
```

`make experiment`는 `results/`의 해당 실험 데이터를 새 측정값으로 교체한다. PNG는 저장소에서 바로 내려받을 수 있다. PNG도 새 측정값으로 내보내려면 Inkscape가 설치된 환경에서 `make figures-png`를 실행한다.

| 캡처할 내용 | 파일 또는 명령 |
|---|---|
| DFS 재귀 호출과 백트래킹 | [route.c의 enumerate](routing/route.c#L65) |
| Bellman–Ford형과 CSA의 순회·완화 및 경로 복원 | [route.c의 search](routing/route.c#L93) |
| CSA의 안정 병합 정렬과 DFS 인접 인덱스 | [route.c의 전처리](routing/route.c#L14) |
| 실행 화면 | `make route-demo` |
| 규모, 검사 횟수, DFS 완주율 | [시간·검사](results/figures/01-scale.svg) · [완주율](results/figures/01-completion.svg) · [CSA 전처리](results/figures/01-preprocessing.svg) |
| 규모 변수 분리 | [정류장 고정](results/figures/01-fixed-stops.svg) · [기록 수 고정](results/figures/01-fixed-rides.svg) |
| 경로 선택지와 입력 순서 | [분기](results/figures/02-branch.svg) · [입력 순서](results/figures/03-order.svg) |
| 반복 질의와 연속 탑승 | [반복 질의](results/figures/04-repeat.svg) · [탑승 구간 확장](results/figures/05-through.svg) · [도달 가능성](results/figures/05-reachability.svg) |
| 배차 간격 5·15·30분 | [배차 비교](results/figures/06-headway.svg) |

## 입력과 측정 조건

- 입력 한 줄은 `from, to, dep, arr, trip, mode`다. 시각은 자정부터 누적 분, 교통수단은 0 또는 1이다. 최초 승차는 검색 시작시각부터, 이후 승차는 직전 도착 3분 후부터 가능하다. 대기 시간은 자유다. 기본 모델은 각 구간을 독립 승차로 처리한다. 확장 모델만 동일 차량의 승하차 정류장 조합을 하나의 직접 탑승으로 추가한다.
- DFS는 정류장 단순 경로를 열거한다. 양의 이동시간과 무제한 대기를 허용하므로 같은 정류장에 돌아오는 경로는 최적 도착시각을 개선하지 못한다. BF는 최대 V−1회 전체 순회하고 변화가 없으면 멈춘다. CSA는 출발순 인덱스를 안정 병합 정렬해 한 번 스캔한다.
- 시드는 7, 17, 27이다. 기본 질의는 서로 다른 정류장 쌍 10개 × 08:00·13:00·18:00이다. 분기 실험은 유효 경로 수를 정확히 셀 수 있도록 5구간을 모두 통과하는 동일 질의 하나를 사용한다. 반복 질의 실험은 시드마다 만든 1,000개 요청의 앞 1·10·100·1,000개를 비교한다. 상세 생성 조건은 [inputs.py](experiments/inputs.py)에 있다.
- 복합 규모 실험은 (정류장, 운행기록)=(8,40), (12,80), (30,500), (60,2000), (120,8000)이다. 각 OD 쌍에 늦은 직행을 하나 넣어 도달을 보장한다. 입력 순서 실험은 같은 기록을 재배열한다. 배차 실험은 동일 노선과 운행 시간대를 쓰므로 배차 간격에 따라 기록 수도 변한다.
- 조건마다 50회 반복하며 질의와 반복에 따라 세 알고리즘의 실행 순서를 회전한다. 동일 프로세스의 단조 시계로 질의 초기화, 계수, 탐색, 경로 복원까지 잰다. 경로 검증·입출력·데이터 생성·인덱스 준비는 질의시간 밖이다. 전처리 시간에는 정렬용 인덱스나 인접 인덱스 생성이 포함된다. BF 전처리 비용은 0이다. 별도 워밍업은 없으며, 작은 입력의 시간에는 시계 호출 비용과 실행 환경의 변동이 반영된다.
- DFS는 질의당 **운행기록 검사 12,000회**를 상한으로 삼았다. `capped=1`이면 반환값은 탐색한 범위의 후보이고 최적해 검증에서 제외한다. 모든 반환 경로는 상한 여부와 관계없이 실제 기록의 정류장·시각·환승 조건을 다시 검사한다. 완주 시 BF·CSA와 도착시각이 일치해야 실행이 계속된다.
- 보조 메모리는 별도로 계측하지 않았다. 측정 기준은 시간, 검사·갱신 횟수, 경로 수, 완주율이다.

## 결과 파일 읽기

| 파일 | 내용 |
|---|---|
| [rides.csv.gz](results/rides.csv.gz) · [queries.csv.gz](results/queries.csv.gz) | 실험에 실제 입력한 시드별 운행기록과 질의. CSV의 ID는 0부터 시작한다. |
| [measurements.csv.gz](results/measurements.csv.gz) | 조건·시드·반복·질의·알고리즘별 원본. 시간 단위 ns. `arrival=-1`은 경로를 찾지 못했다는 뜻이다. 최적성은 `capped`와 함께 판정한다. |
| [datasets.csv](results/datasets.csv) | V, M, Q, 생성기 소요시간. 구간 확장 실험의 `representation_ns`는 원본 차량 운행에서 해당 기록 배열을 만드는 1회 실측값이다. |
| [summary.csv](results/summary.csv) | 검색시간 중앙값·최솟값·최댓값. 검사, 호출, 완성 경로, 순회, 갱신 횟수는 시드·질의별 결정적 값의 중앙값이다. DFS의 시간·계수에 중단된 시도도 포함한다. |
| [repeated.csv](results/repeated.csv) | Q별 전처리 1회 + 앞 Q개 검색시간의 합, 질의시간의 평균·중앙값. 각 지표는 시드·반복 조합 150개의 중앙값이다. |
| [through_pairs.csv](results/through_pairs.csv) | 인접·직접 탑승 모델에서 동일 질의의 최소 도착시각과 변화 분류. 새로 도달한 경우와 양쪽에서 모두 도달한 경우를 구분한다. |

`prep_ns`와 `sort_comparisons`는 같은 조건·시드·반복·알고리즘에 대해 한 번 측정되며 편의상 각 질의 행에 반복 기록한다. 합산할 때는 한 번만 더한다. `checks`는 후보 기록을 읽어 검사한 횟수, `calls/paths`는 DFS 호출/목적지 도달 횟수, `passes`는 BF·CSA의 전체 순회 횟수다. `updates`는 DFS의 목적지 최선값 개선, BF·CSA의 정류장 도착시각 개선 횟수다.

## 출처와 AI 사용 기록

수업에서 제공한 [algorithm-env](https://github.com/lec-algorithm/algorithm-env)에서 환경·정렬 예제·기존 테스트를 가져왔다. 본 프로젝트의 C 경로 탐색 구현, 합성 입력 생성기, 검증, 벤치마크, 그래프 코드는 첨부한 중간 발표와 실험 계획에 맞춰 ChatGPT/Codex가 작성하고 실행했다. CSA의 시간순 스캔 원리는 Dibbelt 외의 [Connection Scan Algorithm](https://doi.org/10.1145/3274661)을 참고한 중간 발표를 따랐다. 이 저장소는 독립 탑승기록과 고정 환승시간을 사용하는 단순화 모델이다.
