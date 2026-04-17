"""구매/재고 관리 SQLite 기반 미니 애플리케이션.

외부 패키지 없이 실행 가능한 MVP 예제입니다.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable


@dataclass
class Item:
    id: int
    item_code: str
    item_name: str
    unit: str
    safety_stock_qty: float


class InventoryDB:
    def __init__(self, db_path: str = "inventory.db") -> None:
        self.db_path = db_path
        self._ensure_parent_dir()

    def _ensure_parent_dir(self) -> None:
        path = Path(self.db_path)
        if path.parent and str(path.parent) != ".":
            path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_code TEXT NOT NULL UNIQUE,
                    item_name TEXT NOT NULL,
                    unit TEXT NOT NULL,
                    safety_stock_qty REAL NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS warehouses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    warehouse_code TEXT NOT NULL UNIQUE,
                    warehouse_name TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS inventory_balances (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_id INTEGER NOT NULL REFERENCES items(id),
                    warehouse_id INTEGER NOT NULL REFERENCES warehouses(id),
                    qty_on_hand REAL NOT NULL DEFAULT 0,
                    qty_available REAL NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                    UNIQUE(item_id, warehouse_id)
                );

                CREATE TABLE IF NOT EXISTS inventory_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    txn_datetime TEXT NOT NULL,
                    txn_type TEXT NOT NULL,
                    ref_no TEXT,
                    item_id INTEGER NOT NULL REFERENCES items(id),
                    warehouse_id INTEGER NOT NULL REFERENCES warehouses(id),
                    qty_change REAL NOT NULL,
                    qty_after REAL NOT NULL,
                    memo TEXT
                );
                """
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO warehouses (warehouse_code, warehouse_name)
                VALUES ('MAIN', '기본창고')
                """
            )

    def add_item(self, item_code: str, item_name: str, unit: str, safety_stock_qty: float = 0) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO items (item_code, item_name, unit, safety_stock_qty)
                VALUES (?, ?, ?, ?)
                """,
                (item_code, item_name, unit, safety_stock_qty),
            )
            item_id = cur.lastrowid
            main_warehouse_id = self._get_warehouse_id(conn, "MAIN")
            conn.execute(
                """
                INSERT OR IGNORE INTO inventory_balances (item_id, warehouse_id, qty_on_hand, qty_available)
                VALUES (?, ?, 0, 0)
                """,
                (item_id, main_warehouse_id),
            )
            return int(item_id)

    def list_items(self) -> list[Item]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, item_code, item_name, unit, safety_stock_qty FROM items ORDER BY id"
            ).fetchall()
            return [Item(**dict(row)) for row in rows]

    def receive(self, item_code: str, qty: float, ref_no: str = "RECEIPT") -> None:
        if qty <= 0:
            raise ValueError("입고 수량은 0보다 커야 합니다.")
        self._move_stock(item_code=item_code, qty_change=qty, txn_type="RECEIPT", ref_no=ref_no)

    def issue(self, item_code: str, qty: float, ref_no: str = "ISSUE") -> None:
        if qty <= 0:
            raise ValueError("출고 수량은 0보다 커야 합니다.")
        self._move_stock(item_code=item_code, qty_change=-qty, txn_type="ISSUE", ref_no=ref_no)

    def get_stock(self, item_code: str) -> dict[str, float]:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT b.qty_on_hand, b.qty_available
                FROM inventory_balances b
                JOIN items i ON i.id = b.item_id
                JOIN warehouses w ON w.id = b.warehouse_id
                WHERE i.item_code = ? AND w.warehouse_code = 'MAIN'
                """,
                (item_code,),
            ).fetchone()
            if row is None:
                raise ValueError(f"존재하지 않는 품목코드: {item_code}")
            return {"qty_on_hand": float(row["qty_on_hand"]), "qty_available": float(row["qty_available"])}

    def _move_stock(self, item_code: str, qty_change: float, txn_type: str, ref_no: str) -> None:
        with self.connect() as conn:
            item = conn.execute("SELECT id FROM items WHERE item_code = ?", (item_code,)).fetchone()
            if item is None:
                raise ValueError(f"존재하지 않는 품목코드: {item_code}")

            item_id = int(item["id"])
            warehouse_id = self._get_warehouse_id(conn, "MAIN")

            balance = conn.execute(
                """
                SELECT id, qty_on_hand, qty_available
                FROM inventory_balances
                WHERE item_id = ? AND warehouse_id = ?
                """,
                (item_id, warehouse_id),
            ).fetchone()

            if balance is None:
                conn.execute(
                    """
                    INSERT INTO inventory_balances (item_id, warehouse_id, qty_on_hand, qty_available)
                    VALUES (?, ?, 0, 0)
                    """,
                    (item_id, warehouse_id),
                )
                qty_on_hand = 0.0
            else:
                qty_on_hand = float(balance["qty_on_hand"])

            after_qty = qty_on_hand + qty_change
            if after_qty < 0:
                raise ValueError(
                    f"재고 부족: 현재 {qty_on_hand}, 요청 변화량 {qty_change}"
                )

            conn.execute(
                """
                UPDATE inventory_balances
                SET qty_on_hand = ?, qty_available = ?, updated_at = datetime('now')
                WHERE item_id = ? AND warehouse_id = ?
                """,
                (after_qty, after_qty, item_id, warehouse_id),
            )
            conn.execute(
                """
                INSERT INTO inventory_ledger (
                    txn_datetime, txn_type, ref_no, item_id, warehouse_id, qty_change, qty_after, memo
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.utcnow().isoformat(timespec="seconds"),
                    txn_type,
                    ref_no,
                    item_id,
                    warehouse_id,
                    qty_change,
                    after_qty,
                    f"{item_code} {txn_type}",
                ),
            )

    def list_ledger(self, item_code: str | None = None) -> Iterable[sqlite3.Row]:
        with self.connect() as conn:
            if item_code:
                rows = conn.execute(
                    """
                    SELECT l.txn_datetime, l.txn_type, i.item_code, l.qty_change, l.qty_after, l.ref_no
                    FROM inventory_ledger l
                    JOIN items i ON i.id = l.item_id
                    WHERE i.item_code = ?
                    ORDER BY l.id DESC
                    """,
                    (item_code,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT l.txn_datetime, l.txn_type, i.item_code, l.qty_change, l.qty_after, l.ref_no
                    FROM inventory_ledger l
                    JOIN items i ON i.id = l.item_id
                    ORDER BY l.id DESC
                    """
                ).fetchall()
            return rows

    @staticmethod
    def _get_warehouse_id(conn: sqlite3.Connection, warehouse_code: str) -> int:
        row = conn.execute(
            "SELECT id FROM warehouses WHERE warehouse_code = ?", (warehouse_code,)
        ).fetchone()
        if row is None:
            raise RuntimeError(f"창고코드 미존재: {warehouse_code}")
        return int(row["id"])
