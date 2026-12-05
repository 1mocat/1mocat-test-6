#!/usr/bin/env python3
"""
Re-implementation of the COBOL BOOKFORUM program.
Reads from src/INPUT.DAT and updates data/ACCOUNTS.DAT, data/BOOKS.DAT, data/TRANSACTIONS.DAT
as the original COBOL does. Designed to be run from the cobol/ directory.
"""

import os
import sys

# Record lengths based on COBOL FD definitions
ACCOUNT_LEN = 4 + 20 + 10  # 34
BOOK_LEN = 4 + 20 + 4      # 28
TRANS_LEN = 4 + 10 + 4 + 4 # 22
INPUT_LEN = 4 + 4 + 4 + 10 # 22

def read_fixed_records(path, rec_len):
    """Read a sequential fixed-length file into list of bytes records."""
    if not os.path.exists(path):
        return []
    with open(path, 'rb') as f:
        data = f.read()
    records = []
    for i in range(0, len(data), rec_len):
        rec = data[i:i+rec_len]
        if len(rec) < rec_len:
            # Pad short last record (as COBOL often does with spaces)
            rec = rec.ljust(rec_len, b' ')
        records.append(rec)
    return records

def write_fixed_records(path, records, rec_len):
    """Write list of records back as fixed-length sequential file."""
    with open(path, 'wb') as f:
        for rec in records:
            if len(rec) < rec_len:
                rec = rec.ljust(rec_len, b' ')
            elif len(rec) > rec_len:
                rec = rec[:rec_len]
            f.write(rec)

def parse_input():
    """Read the single input record."""
    path = 'src/INPUT.DAT'
    if not os.path.exists(path):
        print("Error: Input file is empty")
        sys.exit(1)
    with open(path, 'rb') as f:
        data = f.read()
    if len(data) == 0:
        print("Error: Input file is empty")
        sys.exit(1)
    # Pad to full record length
    rec = data.ljust(INPUT_LEN, b' ')[:INPUT_LEN]
    buyer_id = rec[0:4].decode('ascii', errors='replace')
    seller_id = rec[4:8].decode('ascii', errors='replace')
    book_id = rec[8:12].decode('ascii', errors='replace')
    amount_str = rec[12:22].decode('ascii', errors='replace').strip()
    try:
        # COBOL PIC 9(10) -> integer, V99 ignored since source is integer
        amount = int(amount_str) if amount_str else 0
    except ValueError:
        amount = 0
    return buyer_id, seller_id, book_id, amount

def validate(buyer_id, seller_id, book_id):
    buyer_found = False
    seller_found = False
    book_found = False
    valid_owner = False

    # Check accounts
    accounts = read_fixed_records('data/ACCOUNTS.DAT', ACCOUNT_LEN)
    for rec in accounts:
        acc_id = rec[0:4].decode('ascii', errors='replace')
        if acc_id == buyer_id:
            buyer_found = True
        if acc_id == seller_id:
            seller_found = True

    # Check books
    books = read_fixed_records('data/BOOKS.DAT', BOOK_LEN)
    for rec in books:
        b_id = rec[0:4].decode('ascii', errors='replace')
        owner = rec[24:28].decode('ascii', errors='replace')
        if b_id == book_id:
            book_found = True
            if owner == seller_id:
                valid_owner = True

    print(" ")  # COBOL DISPLAY " ".
    return buyer_found and seller_found and book_found and valid_owner

def process_transaction(buyer_id, seller_id, book_id, amount):
    # Update accounts
    accounts = read_fixed_records('data/ACCOUNTS.DAT', ACCOUNT_LEN)
    for i, rec in enumerate(accounts):
        acc_id = rec[0:4].decode('ascii', errors='replace')
        name = rec[4:24]
        bal_str = rec[24:34].decode('ascii', errors='replace')
        try:
            balance = int(bal_str)
        except ValueError:
            balance = 0
        if acc_id == buyer_id:
            balance -= amount
        if acc_id == seller_id:
            balance += amount
        # Rewrite with zero-padded balance
        new_bal = f"{max(0, balance):010d}".encode('ascii')  # COBOL numeric doesn't go negative easily, but clamp
        accounts[i] = rec[0:24] + new_bal
    write_fixed_records('data/ACCOUNTS.DAT', accounts, ACCOUNT_LEN)

    # Update books
    books = read_fixed_records('data/BOOKS.DAT', BOOK_LEN)
    for i, rec in enumerate(books):
        b_id = rec[0:4].decode('ascii', errors='replace')
        if b_id == book_id:
            # Update owner
            books[i] = rec[0:24] + buyer_id.encode('ascii')[:4].ljust(4)
    write_fixed_records('data/BOOKS.DAT', books, BOOK_LEN)

    # Append transaction
    # TRANS: BOOK(4) AMOUNT(10) SELLER(4) BUYER(4)
    trans_rec = (
        book_id.encode('ascii')[:4].ljust(4) +
        f"{amount:010d}".encode('ascii') +
        seller_id.encode('ascii')[:4].ljust(4) +
        buyer_id.encode('ascii')[:4].ljust(4)
    )
    with open('data/TRANSACTIONS.DAT', 'ab') as f:
        f.write(trans_rec)

    print("Transaction completed successfully")

def main():
    # Ensure we are conceptually in cobol/ ; paths are relative
    buyer_id, seller_id, book_id, amount = parse_input()
    if validate(buyer_id, seller_id, book_id):
        process_transaction(buyer_id, seller_id, book_id, amount)
    else:
        print("Transaction failed due to validation errors")

if __name__ == '__main__':
    main()
