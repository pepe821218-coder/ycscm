# 구매/재고 관리 프로그램 전체 구조 + 화면 + DB 설계

## 1) 목표 및 범위

이 문서는 **중소/중견 유통·제조 조직**에서 사용할 수 있는 구매/재고 관리 프로그램의 기준 설계안입니다.

- 핵심 목표
  - 구매 요청부터 발주, 입고, 재고 반영, 출고, 재고조정까지의 흐름 표준화
  - 품목·창고·로트/유통기한 단위의 재고 가시성 확보
  - 재고 정확도(장부 vs 실사) 향상 및 원가 추적 기반 마련

- 포함 범위
  - 구매 관리 (구매요청, 발주, 입고, 반품)
  - 재고 관리 (재고조회, 이동, 조정, 실사)
  - 마스터 관리 (품목, 거래처, 창고, 사용자/권한)
  - 기초 대시보드/리포트

---

## 2) 전체 시스템 구조 (아키텍처)

### 2.1 논리 아키텍처

1. **프론트엔드 (Web Admin)**
   - React/Vue 기반 SPA
   - 역할: 화면/입력 검증/리스트 필터링/대시보드 시각화

2. **백엔드 API 서버**
   - REST API (필요 시 GraphQL 병행)
   - 역할: 업무 규칙 처리, 트랜잭션 처리, 권한 검증, 이벤트 발행

3. **DB (RDBMS 권장: PostgreSQL/MySQL)**
   - 역할: 트랜잭션 데이터 정합성 보장
   - ACID 기반으로 입고/출고/재고조정 원장 관리

4. **배치/워커 (선택)**
   - 역할: 야간 집계, 안전재고 알림, ABC 분석, 이메일/슬랙 알림

5. **파일 스토리지 (선택)**
   - 역할: 발주서 PDF, 첨부파일(거래명세서, 검수사진) 저장

### 2.2 물리 아키텍처(예시)

- Client → API Gateway/Nginx → App Server (2대 이상, 오토스케일)
- App Server ↔ RDBMS (Primary + Read Replica)
- Redis (세션/캐시), Queue (비동기 작업)
- Object Storage (문서 첨부)

### 2.3 핵심 설계 원칙

- **재고는 “현재수량 컬럼” + “재고원장(이력)”을 함께 관리**
- 모든 이동(입고/출고/이동/조정)은 원장 테이블에 기록
- 취소/정정은 하드삭제 대신 상태변경 + 보정 트랜잭션 방식
- 멀티창고, 멀티로케이션, 로트/유통기한 확장 가능하게 설계

---

## 3) 업무 프로세스 (핵심 플로우)

### 3.1 구매 플로우

1. 구매요청(PR) 등록
2. 승인(옵션: 결재라인)
3. 발주(PO) 생성 및 거래처 전송
4. 입고 처리(GRN)
5. 검수/불량 분리
6. 재고 반영
7. 매입정산(외부 회계 연동 가능)

### 3.2 재고 플로우

- 출고요청 → 출고확정 → 재고차감
- 창고간 이동요청 → 이동출고/이동입고
- 재고조정(파손/분실/유효기간경과/실사차이)
- 주기적 실사(사이클카운트) → 차이분 조정 반영

---

## 4) 화면 설계 (메뉴/주요 화면)

## 4.1 공통

- 로그인
- 대시보드
- 알림센터 (재고부족, 납기지연, 유통기한 임박)

### 4.2 마스터 관리

1. **품목 관리**
   - 필드: 품목코드, 품목명, 규격, 단위, 바코드, 안전재고, 기본거래처, 사용여부
2. **거래처 관리**
   - 필드: 거래처코드, 상호, 담당자, 결제조건, 리드타임, 사용여부
3. **창고/로케이션 관리**
   - 필드: 창고코드, 로케이션, 온도구분, 사용여부
4. **사용자/권한 관리**
   - RBAC 기반 (구매담당, 창고담당, 관리자, 조회전용)

### 4.3 구매 관리 화면

1. **구매요청 목록/등록**
   - 목록: 상태(요청/승인/반려), 요청일, 요청자, 우선순위
   - 상세: 품목별 요청수량, 필요일, 요청사유

2. **발주서(PO) 목록/등록/상세**
   - 거래처별 발주 생성
   - 품목별 단가, 납기일, 부가세, 합계
   - 발주 상태: 작성중/발주완료/부분입고/입고완료/종결

3. **입고 처리 화면**
   - PO 기준 입고(부분입고 가능)
   - 검수결과(정상/불량)
   - 로트번호/유통기한 입력

4. **매입반품 화면**
   - 반품 사유, 수량, 반품전표 발행

### 4.4 재고 관리 화면

1. **현재고 조회**
   - 조건: 품목, 창고, 로트, 유통기한, 재고상태(가용/불량/보류)

2. **재고 원장(이력) 조회**
   - 입고/출고/이동/조정 내역 시간순 추적
   - 전표번호/작업자/사유 조회

3. **재고 이동 처리**
   - 출발창고/도착창고, 이동수량, 이동상태

4. **재고 조정 처리**
   - 조정유형(증가/감소), 사유코드, 승인자

5. **재고 실사 관리**
   - 실사 계획 생성
   - 실사결과 입력(실사수량 vs 장부수량)
   - 차이 조정 자동전표 생성

### 4.5 리포트/대시보드

- 품목별 재고회전율
- 안전재고 미달 품목
- 유통기한 임박 품목
- 거래처 납기 준수율
- 월별 구매금액/입고금액

---

## 5) DB 설계 (ERD + 테이블 정의)

아래는 확장성을 고려한 핵심 테이블입니다.

### 5.1 핵심 엔터티

- `items` (품목)
- `vendors` (거래처)
- `warehouses` / `warehouse_locations` (창고/로케이션)
- `purchase_requests` / `purchase_request_lines`
- `purchase_orders` / `purchase_order_lines`
- `goods_receipts` / `goods_receipt_lines`
- `inventory_balances` (현재고)
- `inventory_ledger` (재고원장)
- `stock_transfers` / `stock_transfer_lines`
- `stock_adjustments` / `stock_adjustment_lines`
- `stocktakes` / `stocktake_lines`
- `users` / `roles` / `user_roles`

### 5.2 ERD 관계 요약

- item 1:N purchase_request_lines
- purchase_request 1:N purchase_request_lines
- purchase_order 1:N purchase_order_lines
- purchase_order_lines N:1 items
- goods_receipt_lines N:1 purchase_order_lines
- inventory_ledger N:1 items, N:1 warehouses, N:1 warehouse_locations(옵션)
- inventory_balances는 (item_id, warehouse_id, location_id, lot_no, expiry_date) 조합 유니크

### 5.3 테이블 스키마 샘플 (DDL, PostgreSQL 기준)

```sql
-- 1) 품목
CREATE TABLE items (
  id BIGSERIAL PRIMARY KEY,
  item_code VARCHAR(50) NOT NULL UNIQUE,
  item_name VARCHAR(200) NOT NULL,
  spec VARCHAR(200),
  unit VARCHAR(20) NOT NULL,
  barcode VARCHAR(100),
  safety_stock_qty NUMERIC(18,3) DEFAULT 0,
  lead_time_days INT DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 2) 거래처
CREATE TABLE vendors (
  id BIGSERIAL PRIMARY KEY,
  vendor_code VARCHAR(50) NOT NULL UNIQUE,
  vendor_name VARCHAR(200) NOT NULL,
  contact_name VARCHAR(100),
  contact_email VARCHAR(200),
  contact_phone VARCHAR(50),
  payment_term VARCHAR(100),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 3) 창고
CREATE TABLE warehouses (
  id BIGSERIAL PRIMARY KEY,
  warehouse_code VARCHAR(50) NOT NULL UNIQUE,
  warehouse_name VARCHAR(100) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE warehouse_locations (
  id BIGSERIAL PRIMARY KEY,
  warehouse_id BIGINT NOT NULL REFERENCES warehouses(id),
  location_code VARCHAR(50) NOT NULL,
  location_name VARCHAR(100),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (warehouse_id, location_code)
);

-- 4) 구매요청
CREATE TABLE purchase_requests (
  id BIGSERIAL PRIMARY KEY,
  pr_no VARCHAR(50) NOT NULL UNIQUE,
  request_date DATE NOT NULL,
  requester_id BIGINT NOT NULL,
  status VARCHAR(30) NOT NULL, -- REQUESTED/APPROVED/REJECTED/CLOSED
  memo TEXT,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE purchase_request_lines (
  id BIGSERIAL PRIMARY KEY,
  purchase_request_id BIGINT NOT NULL REFERENCES purchase_requests(id),
  item_id BIGINT NOT NULL REFERENCES items(id),
  request_qty NUMERIC(18,3) NOT NULL,
  needed_date DATE,
  note TEXT
);

-- 5) 발주
CREATE TABLE purchase_orders (
  id BIGSERIAL PRIMARY KEY,
  po_no VARCHAR(50) NOT NULL UNIQUE,
  vendor_id BIGINT NOT NULL REFERENCES vendors(id),
  order_date DATE NOT NULL,
  expected_date DATE,
  status VARCHAR(30) NOT NULL, -- DRAFT/ORDERED/PARTIAL_RECEIVED/RECEIVED/CLOSED
  currency VARCHAR(10) DEFAULT 'KRW',
  total_amount NUMERIC(18,2) DEFAULT 0,
  created_by BIGINT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE purchase_order_lines (
  id BIGSERIAL PRIMARY KEY,
  purchase_order_id BIGINT NOT NULL REFERENCES purchase_orders(id),
  item_id BIGINT NOT NULL REFERENCES items(id),
  ordered_qty NUMERIC(18,3) NOT NULL,
  received_qty NUMERIC(18,3) NOT NULL DEFAULT 0,
  unit_price NUMERIC(18,2) NOT NULL DEFAULT 0,
  vat_rate NUMERIC(5,2) NOT NULL DEFAULT 10.00,
  line_amount NUMERIC(18,2) NOT NULL DEFAULT 0
);

-- 6) 입고
CREATE TABLE goods_receipts (
  id BIGSERIAL PRIMARY KEY,
  grn_no VARCHAR(50) NOT NULL UNIQUE,
  purchase_order_id BIGINT NOT NULL REFERENCES purchase_orders(id),
  receipt_date DATE NOT NULL,
  warehouse_id BIGINT NOT NULL REFERENCES warehouses(id),
  status VARCHAR(30) NOT NULL, -- RECEIVED/INSPECTED/POSTED/CANCELLED
  created_by BIGINT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE goods_receipt_lines (
  id BIGSERIAL PRIMARY KEY,
  goods_receipt_id BIGINT NOT NULL REFERENCES goods_receipts(id),
  purchase_order_line_id BIGINT NOT NULL REFERENCES purchase_order_lines(id),
  item_id BIGINT NOT NULL REFERENCES items(id),
  receipt_qty NUMERIC(18,3) NOT NULL,
  accepted_qty NUMERIC(18,3) NOT NULL,
  rejected_qty NUMERIC(18,3) NOT NULL DEFAULT 0,
  lot_no VARCHAR(100),
  expiry_date DATE,
  location_id BIGINT REFERENCES warehouse_locations(id)
);

-- 7) 현재고
CREATE TABLE inventory_balances (
  id BIGSERIAL PRIMARY KEY,
  item_id BIGINT NOT NULL REFERENCES items(id),
  warehouse_id BIGINT NOT NULL REFERENCES warehouses(id),
  location_id BIGINT REFERENCES warehouse_locations(id),
  lot_no VARCHAR(100),
  expiry_date DATE,
  qty_on_hand NUMERIC(18,3) NOT NULL DEFAULT 0,
  qty_available NUMERIC(18,3) NOT NULL DEFAULT 0,
  qty_reserved NUMERIC(18,3) NOT NULL DEFAULT 0,
  updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
  UNIQUE (item_id, warehouse_id, location_id, lot_no, expiry_date)
);

-- 8) 재고원장
CREATE TABLE inventory_ledger (
  id BIGSERIAL PRIMARY KEY,
  txn_datetime TIMESTAMP NOT NULL DEFAULT NOW(),
  txn_type VARCHAR(30) NOT NULL, -- RECEIPT/ISSUE/TRANSFER_IN/TRANSFER_OUT/ADJUSTMENT/RETURN
  ref_type VARCHAR(30),
  ref_id BIGINT,
  ref_no VARCHAR(50),
  item_id BIGINT NOT NULL REFERENCES items(id),
  warehouse_id BIGINT NOT NULL REFERENCES warehouses(id),
  location_id BIGINT REFERENCES warehouse_locations(id),
  lot_no VARCHAR(100),
  expiry_date DATE,
  qty_change NUMERIC(18,3) NOT NULL,
  qty_after NUMERIC(18,3),
  reason_code VARCHAR(30),
  created_by BIGINT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_inventory_ledger_item_time
  ON inventory_ledger (item_id, txn_datetime);
CREATE INDEX idx_inventory_ledger_warehouse_time
  ON inventory_ledger (warehouse_id, txn_datetime);
```

---

## 6) 트랜잭션/정합성 설계 포인트

1. **입고 확정 시**
   - `goods_receipt_lines.accepted_qty` 기준으로
   - `inventory_balances` UPSERT (+)
   - `inventory_ledger` RECEIPT 기록
   - 동일 트랜잭션에서 처리

2. **출고 확정 시**
   - 가용재고 검증 (`qty_available >= 요청수량`)
   - `inventory_balances` 차감
   - `inventory_ledger` ISSUE 기록

3. **재고조정 시**
   - 증감 방향에 따라 `qty_change` (+/-)
   - 사유코드 필수화(파손/분실/실사차이)

4. **동시성 제어**
   - 재고행 잠금(`SELECT ... FOR UPDATE`)으로 이중차감 방지
   - 혹은 낙관적 락(version 컬럼) 적용

---

## 7) 권한/감사 로그 설계

- 역할 예시
  - `ADMIN`: 전체 권한
  - `PURCHASER`: PR/PO/입고 등록
  - `WAREHOUSE`: 입출고/실사/조정
  - `VIEWER`: 조회 전용

- 감사 로그
  - 전표 상태 변경(승인/반려/취소)
  - 재고조정, 단가변경, 마스터 변경 이력 필수 기록

---

## 8) API 예시 (REST)

- `GET /api/items`
- `POST /api/purchase-requests`
- `POST /api/purchase-orders`
- `POST /api/goods-receipts/{id}/post` (입고확정)
- `GET /api/inventory/balances`
- `GET /api/inventory/ledger`
- `POST /api/inventory/adjustments`
- `POST /api/stock-transfers`

---

## 9) 초기 구축 우선순위(MVP)

1. 마스터(품목/거래처/창고)
2. 발주(PO)
3. 입고 + 현재고 + 재고원장
4. 현재고 조회/재고이력 조회
5. 재고조정/실사
6. 알림/리포트

---

## 10) 확장 아이디어

- 바코드/QR 스캔(모바일 PDA)
- FIFO/FEFO 출고 로직
- 수요예측 기반 자동발주
- 회계/ERP 연동 (매입전표 자동생성)
- 멀티법인/멀티통화

