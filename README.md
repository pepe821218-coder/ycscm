# 구매/재고 관리 MVP (SQLite + Python CLI)

이 저장소는 "구매/재고 관리 프로그램"을 실제로 **프로그램화**할 수 있도록,
문서 설계안을 바탕으로 동작하는 최소 실행 예제를 제공합니다.

## 포함 기능 (MVP)

- 품목 등록
- 입고 / 출고
- 현재고 조회
- 재고원장(이력) 조회
- SQLite 기반 영속 저장

## 실행 방법

```bash
python3 cli.py --db ./data/inventory.db init
python3 cli.py --db ./data/inventory.db add-item ITEM001 "볼트 M8" EA --safety-stock 100
python3 cli.py --db ./data/inventory.db receive ITEM001 50 --ref-no GRN-20260417-001
python3 cli.py --db ./data/inventory.db issue ITEM001 20 --ref-no ISSUE-20260417-001
python3 cli.py --db ./data/inventory.db stock ITEM001
python3 cli.py --db ./data/inventory.db ledger --item-code ITEM001
```

## 구조

- `cli.py`: 실행 진입점 (argparse)
- `src/inventory_app.py`: DB 스키마/업무 로직
- `purchase_inventory_system_design_ko.md`: 상위 설계 문서

## 다음 단계 권장

1. FastAPI로 API 계층 추가
2. 사용자/권한(RBAC) 및 승인 프로세스 도입
3. 발주(PO), 입고(GRN) 화면/전표 단위 상세 모델링
4. 테스트 코드(pytest)와 마이그레이션 도구(alembic) 도입
