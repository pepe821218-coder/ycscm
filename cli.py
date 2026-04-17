#!/usr/bin/env python3
"""구매/재고 관리 MVP CLI."""

from __future__ import annotations

import argparse
from typing import Any

from src.inventory_app import InventoryDB


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="구매/재고 관리 MVP CLI")
    parser.add_argument("--db", default="inventory.db", help="SQLite DB 경로")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="DB 스키마 초기화")

    p_add_item = sub.add_parser("add-item", help="품목 등록")
    p_add_item.add_argument("item_code")
    p_add_item.add_argument("item_name")
    p_add_item.add_argument("unit")
    p_add_item.add_argument("--safety-stock", type=float, default=0)

    sub.add_parser("list-items", help="품목 목록")

    p_receive = sub.add_parser("receive", help="입고")
    p_receive.add_argument("item_code")
    p_receive.add_argument("qty", type=float)
    p_receive.add_argument("--ref-no", default="RECEIPT")

    p_issue = sub.add_parser("issue", help="출고")
    p_issue.add_argument("item_code")
    p_issue.add_argument("qty", type=float)
    p_issue.add_argument("--ref-no", default="ISSUE")

    p_stock = sub.add_parser("stock", help="현재고 조회")
    p_stock.add_argument("item_code")

    p_ledger = sub.add_parser("ledger", help="재고원장 조회")
    p_ledger.add_argument("--item-code", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    db = InventoryDB(db_path=args.db)

    try:
        if args.command == "init":
            db.init_schema()
            print("✅ DB 초기화 완료")

        elif args.command == "add-item":
            db.init_schema()
            item_id = db.add_item(
                item_code=args.item_code,
                item_name=args.item_name,
                unit=args.unit,
                safety_stock_qty=args.safety_stock,
            )
            print(f"✅ 품목 등록 완료: id={item_id}")

        elif args.command == "list-items":
            db.init_schema()
            items = db.list_items()
            for it in items:
                print(f"{it.id}\t{it.item_code}\t{it.item_name}\t{it.unit}\t안전재고:{it.safety_stock_qty}")

        elif args.command == "receive":
            db.init_schema()
            db.receive(args.item_code, args.qty, args.ref_no)
            stock = db.get_stock(args.item_code)
            print(f"✅ 입고 완료: {args.item_code}, 현재고={stock['qty_on_hand']}")

        elif args.command == "issue":
            db.init_schema()
            db.issue(args.item_code, args.qty, args.ref_no)
            stock = db.get_stock(args.item_code)
            print(f"✅ 출고 완료: {args.item_code}, 현재고={stock['qty_on_hand']}")

        elif args.command == "stock":
            db.init_schema()
            stock = db.get_stock(args.item_code)
            print(f"{args.item_code} 현재고={stock['qty_on_hand']} 가용={stock['qty_available']}")

        elif args.command == "ledger":
            db.init_schema()
            rows = db.list_ledger(args.item_code)
            for r in rows:
                print(
                    f"{r['txn_datetime']}\t{r['txn_type']}\t{r['item_code']}\t"
                    f"변화:{r['qty_change']}\t잔량:{r['qty_after']}\t참조:{r['ref_no']}"
                )

    except Exception as exc:
        print(f"❌ 오류: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
