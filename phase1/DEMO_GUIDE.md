# Phase 1 - Quick Start Guide

## Automated Testing

The easiest way to test Phase 1:

```bash
python quick_test.py
```

This will:
1. Start the BAS server automatically
2. Run all automated tests
3. Clean up and stop the server

## Manual Testing

### Step 1: Start the Server

Open a terminal:
```bash
python bas_server.py
```

Keep this terminal open. You should see:
```
============================================================
Bank Application Server (BAS) - Phase 1
============================================================
[BAS] Created user: alice (ID: 1001) with balance $15,000.00
[BAS] Created user: bob (ID: 1002) with balance $25,000.00
[BAS] Created user: charlie (ID: 1003) with balance $50,000.00
[BAS] Server ready. URI: PYRO:banking.bas@localhost:9091
```

### Step 2: Start the Client

Open a **NEW** terminal:
```bash
python bc_client.py
```

### Step 3: Login

Use one of these accounts:
- `charlie` / `charlie_pass` (Balance: $50,000)
- `alice` / `alice_pass` (Balance: $15,000)
- `bob` / `bob_pass` (Balance: $25,000)

### Step 4: Try Operations

1. **View Balance**: Option 1
2. **Submit Transfer**: Option 2
   - Try recipient ID: `1002` (Bob)
   - Try different amounts to test fee tiers:
     - $1,500 → Fee: $0.00 (free tier)
     - $5,000 → Fee: $12.50
     - $10,000 → Fee: $20.00 (capped)
3. **Check Transfer Status**: Option 3
4. **View History**: Option 4

## Test Scenarios

### Scenario 1: Free Tier
- Login as `charlie`
- Transfer $1,500 to Bob (ID: 1002)
- Expected fee: $0.00

### Scenario 2: Entry Tier
- Transfer $5,000 to Bob
- Expected fee: $12.50 (0.25% of $5,000)

### Scenario 3: Capped Fee
- Transfer $10,000 to Bob
- Expected fee: $20.00 (capped, not $25.00)

### Scenario 4: Insufficient Funds
- Login as `alice` ($15,000)
- Try to transfer $20,000
- Expected: Rejection with error message

### Scenario 5: Invalid Recipient
- Try to transfer to ID: 9999
- Expected: "Recipient account not found"

## Fee Calculation Reference

| Amount Range | Fee % | Cap |
|---|---|---|
| $0 - $2,000 | 0% | - |
| $2,000.01 - $10,000 | 0.25% | $20 |
| $10,000.01 - $20,000 | 0.20% | $25 |
| $20,000.01 - $50,000 | 0.125% | $40 |
| $50,000.01 - $100,000 | 0.08% | $50 |
| $100,000.01+ | 0.05% | $100 |

## Troubleshooting

**"Cannot connect to server"**
- Make sure `bas_server.py` is running in another terminal
- Check that port 9091 is not blocked

**"Module not found: Pyro5"**
```bash
pip install Pyro5
```

**Server is not responding**
- Restart the server (Ctrl+C, then run again)
- Data is stored in-memory, so it resets on restart
