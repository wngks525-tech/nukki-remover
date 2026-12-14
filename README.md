# nukki-remover

흰 배경(밝은 배경) 이미지를 투명 PNG로 바꾸는 로컬 웹앱. 여러 장을 한 번에 끌어다 놓고 처리, 결과는 ZIP으로 한꺼번에 받는다.

## 방식

AI 모델 없이 밝기 기준으로 배경을 지운다.

- 기준값(threshold)보다 어두운 부분은 완전 불투명으로 확정
- 경계 폭(feather)만 부드럽게 이어 붙임
- 그래서 피사체가 반투명해지지 않는다

흰 배경 위 상품·로고·손글씨처럼 배경이 밝고 균일한 이미지에 맞다. 복잡한 사진 배경에는 맞지 않는다.

## 윈도우: exe로 바로 실행

[Releases](https://github.com/wngks525-tech/nukki-remover/releases/latest)에서 `nukki.exe`를 받아 더블클릭한다. 파이썬 설치 필요 없음.

- 처음 실행 때 "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**
- 검은 창이 같이 뜨는데, 그 창을 닫으면 프로그램이 꺼진다
- 결과 PNG는 exe와 같은 폴더의 `누끼결과/`에 저장된다

## 실행 (파이썬)

```bash
pip install -r requirements.txt
python nukki_app.py
```

브라우저가 `http://127.0.0.1:5050`으로 열린다. 결과 PNG는 `누끼결과/` 폴더에도 저장된다.
