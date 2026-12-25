#!/usr/bin/env python3
"""Can a "distributed" tokenized asset be sent to any wallet? Plus a Rayls mainnet token snapshot. READ-ONLY.

A. Ethereum: for six tokenized assets, simulates (eth_call only) a transfer from a real holder
     1) to a brand-new wallet   2) to another existing holder (control)   3) of more than the holder owns (sanity)
   A row counts only if the control is accepted and the sanity call is refused.
B. Rayls mainnet: records chain id, head block and the tokens listed by the Rayls explorer, read back from the RPC.
C. Saves copies of the RWA.xyz pages the article cites, with their hashes.

No private key, no wallet, no transaction. eth_call simulates and changes nothing on any chain. Standard library only.
Usage:  python rwa_check.py            (live run, writes folder rwa_out)
        python rwa_check.py --selftest (offline logic test on made-up data)
"""
import argparse, datetime, hashlib, json, os, sys, time, urllib.request, urllib.error, zipfile

ETH_RPCS = ["https://ethereum-rpc.publicnode.com", "https://eth.drpc.org", "https://1rpc.io/eth", "https://rpc.mevblocker.io"]
ETH_EXPLORER = "https://eth.blockscout.com/api/v2"
RAYLS_RPCS = ["https://mainnet-rpc.rayls.com/"]                 # docs.rayls.com, Public Chain reference, modified 22 Oct 2026
RAYLS_EXPLORER = "https://explorer.rayls.com/api/v2"
RAYLS_CHAIN_ID = 72957
# name: (token address, where the address was published)
TOKENS = {
    "USTB":  ("0x43415eB6ff9DB7E26A15b704e7A3eDCe97d31C4e", "https://docs.superstate.com/investors/smart-contracts"),
    "USYC":  ("0x136471a34f6ef19fE571EFFC1CA711fdb8E49f2b", "https://developers.circle.com/tokenized/usyc/smart-contracts"),
    "OUSG":  ("0x1B19C19393e2d034D8Ff31ff34c81252FcBbee92", "https://docs.ondo.finance/addresses"),
    "USDY":  ("0x96F6eF951840721AdBF46Ac996b59E0235CB985C", "https://docs.ondo.finance/addresses"),
    "PAXG":  ("0x45804880De22913dAFE09f4980848ECE6EcbAf78", "https://github.com/paxosglobal/paxos-gold-contract"),
    "BUIDL": ("0x7712c34205737192402172409a8f7ccef8aa2aec", "https://etherscan.io/token/0x7712c34205737192402172409a8f7ccef8aa2aec (explorer label, not an issuer page)"),
}
PAGES = {"networks": "https://app.rwa.xyz/networks",
         "framework": "https://app.rwa.xyz/blog/a-new-framework-for-tokenized-assets-distributed-and-represented"}
PAGES.update({k: "https://app.rwa.xyz/assets/" + k for k in TOKENS})
UA = {"User-Agent": "Mozilla/5.0 (rwa-check, read-only)", "Content-Type": "application/json"}
ZERO = "0x" + "0" * 40
TRANSPORT = None
OUT = {}
LOG = []

# ---------- keccak-256 (to derive topics and selectors myself) ----------
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
       0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
       0x000000000000800A, 0x800000008000000A, 0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1
def _rol(x, n): n %= 64; return ((x << n) | (x >> (64 - n))) & _M
def _f(s):
    for rc in _RC:
        c = [s[x][0] ^ s[x][1] ^ s[x][2] ^ s[x][3] ^ s[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        s = [[s[x][y] ^ d[x] for y in range(5)] for x in range(5)]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5): b[y][(2 * x + 3 * y) % 5] = _rol(s[x][y], _ROT[x][y])
        s = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
        s[0][0] ^= rc
    return s
def keccak(data):
    rate = 136; p = bytearray(data) + b"\x01"
    while len(p) % rate: p += b"\x00"
    p[-1] |= 0x80
    s = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        blk = p[off:off + rate]
        for i in range(rate // 8): s[i % 5][i // 5] ^= int.from_bytes(blk[8 * i:8 * i + 8], "little")
        s = _f(s)
    return b"".join(s[i % 5][i // 5].to_bytes(8, "little") for i in range(4))
assert keccak(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
def topic(sig): return "0x" + keccak(sig.encode()).hex()
def selector(sig): return "0x" + keccak(sig.encode()).hex()[:8]
T_TRANSFER = topic("Transfer(address,address,uint256)")
T_CONF = topic("ConfidentialTransfer(address,address,bytes32)")

# ---------- plumbing ----------
def now(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def low(x): return (x or "").lower()
def say(s=""): LOG.append(s); print(s, flush=True)
def pad(a): return "0" * 24 + low(a)[2:]
def num(n): return format(n, "064x")
T_TRANSFER = topic("Transfer(address,address,uint256)")
FRESH = "0x" + keccak(b"rail program fresh recipient 2026-12-23")[-20:].hex()

class Reverted(Exception):
    pass

def reason_of(err):
    d = err.get("data")
    if isinstance(d, dict): d = d.get("data")
    if isinstance(d, str) and d.startswith("0x08c379a0") and len(d) > 138:
        n = int(d[74:138], 16)
        return "Error: " + bytes.fromhex(d[138:138 + 2 * n]).decode("utf-8", "replace")
    if isinstance(d, str) and len(d) >= 10: return "custom error " + d[:10] + " | " + str(err.get("message", ""))[:80]
    return str(err.get("message", ""))[:120]

def rpc(urls, method, params):
    errs = []
    for attempt in range(2):
        for u in urls:
            try:
                if TRANSPORT: return TRANSPORT(u, method, params)
                body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
                try:
                    with urllib.request.urlopen(urllib.request.Request(u, data=body, headers=UA), timeout=45) as r:
                        j = json.loads(r.read())
                except urllib.error.HTTPError as h:
                    j = json.loads(h.read())
                time.sleep(0.12)
                e = j.get("error")
                if e:
                    if method == "eth_call" and (e.get("code") == 3 or "revert" in str(e.get("message", "")).lower()):
                        raise Reverted(reason_of(e))
                    errs.append(f"{u}: {str(e)[:90]}"); continue
                if "result" not in j: errs.append(f"{u}: no result"); continue
                return j["result"]
            except Reverted:
                raise
            except Exception as x:
                errs.append(f"{u}: {str(x)[:90]}")
        time.sleep(1.5)
    raise RuntimeError(" | ".join(errs[-3:]))

def get(url, as_json=True):
    if TRANSPORT: return TRANSPORT(url, "GET", None)
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"], "Accept": "application/json" if as_json else "text/html"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    time.sleep(0.3)
    return json.loads(data) if as_json else data

def call(rpcs, to, data, tag="latest", sender=None):
    tx = {"to": to, "data": data}
    if sender: tx["from"] = sender
    return rpc(rpcs, "eth_call", [tx, tag])

def as_int(x): return int(x, 16) if x and x != "0x" else None

def as_text(x):
    try:
        b = bytes.fromhex(x[2:])
        if len(b) >= 64: return b[64:64 + int.from_bytes(b[32:64], "big")].decode("utf-8", "replace")
        return b.rstrip(b"\0").decode("utf-8", "replace")
    except Exception:
        return None

def read(rpcs, addr, sig, tag, arg=""):
    try: return call(rpcs, addr, selector(sig) + arg, tag)
    except Exception: return None

def find_holders(addr, tag, head, want=6):
    """Real holders with a non-zero balance at the pinned block. Explorer list first, recent Transfer logs as fallback."""
    cands, source = [], "explorer holder list"
    try:
        for it in get(f"{ETH_EXPLORER}/tokens/{addr}/holders")["items"]:
            cands.append((low(it["address"]["hash"]), bool(it["address"].get("is_contract"))))
    except Exception as x:
        say(f"    explorer holder list failed ({str(x)[:70]}); using Transfer logs")
    if len(cands) < 2:
        source, seen, hi = "recent Transfer logs", [], head
        for _ in range(80):
            try: logs = rpc(ETH_RPCS, "eth_getLogs", [{"address": addr, "topics": [T_TRANSFER], "fromBlock": hex(max(hi - 4999, 0)), "toBlock": hex(hi)}])
            except Exception as x:
                say(f"    log query stopped: {str(x)[:90]}"); break
            seen += [low("0x" + l["topics"][2][-40:]) for l in reversed(logs) if len(l["topics"]) > 2]
            seen = list(dict.fromkeys(a for a in seen if a != ZERO))
            hi -= 5000
            if len(seen) >= 25 or hi <= 0: break
        cands = [(a, None) for a in seen]
    cands.sort(key=lambda c: bool(c[1]))                       # ordinary wallets before contracts
    out = []
    for a, is_contract in cands[:40]:
        if a in (ZERO, FRESH, low(addr)): continue
        bal = as_int(read(ETH_RPCS, addr, "balanceOf(address)", tag, pad(a)))
        if not bal: continue
        if is_contract is None:
            code = rpc(ETH_RPCS, "eth_getCode", [a, tag]); is_contract = code not in ("0x", None)
        out.append({"address": a, "balance": bal, "is_contract": bool(is_contract)})
        if len(out) >= want: break
    return out, source

def simulate(addr, sender, to, amount, tag):
    try:
        r = call(ETH_RPCS, addr, selector("transfer(address,uint256)") + pad(to) + num(amount), tag, sender)
    except Reverted as x:
        return "refused", str(x)
    except Exception as x:
        return "unknown", str(x)[:120]
    if r in ("0x", None) or int(r, 16) == 1: return "accepted", ""
    return "refused", "transfer returned false"

def part_a():
    say("\n=== A. Ethereum: can the token be sent to a brand-new wallet? (simulation only) ===")
    cid = int(rpc(ETH_RPCS, "eth_chainId", []), 16)
    if cid != 1: raise RuntimeError("not Ethereum mainnet")
    head = int(rpc(ETH_RPCS, "eth_blockNumber", []), 16) - 8
    tag = hex(head)
    fresh_nonce = int(rpc(ETH_RPCS, "eth_getTransactionCount", [FRESH, tag]), 16)
    fresh_code = rpc(ETH_RPCS, "eth_getCode", [FRESH, tag])
    say(f"start block: {head:,}")
    say(f"fresh recipient {FRESH}: transactions sent {fresh_nonce}, code {fresh_code}")
    OUT["eth"] = {"block": head, "fresh": FRESH, "fresh_nonce": fresh_nonce, "fresh_code": fresh_code, "tokens": {}}
    for name, (addr, src) in TOKENS.items():
        say(f"\n  {name}  {addr}")
        t = {"address": addr, "address_source": src, "rows": []}
        OUT["eth"]["tokens"][name] = t
        try:
            head = int(rpc(ETH_RPCS, "eth_blockNumber", []), 16) - 8      # pinned per token, so free nodes still hold the state
            tag = hex(head); t["block"] = head
            say(f"    pinned block: {head:,}")
            t["name"] = as_text(read(ETH_RPCS, addr, "name()", tag) or "0x")
            t["symbol"] = as_text(read(ETH_RPCS, addr, "symbol()", tag) or "0x")
            dec = as_int(read(ETH_RPCS, addr, "decimals()", tag))
            sup = as_int(read(ETH_RPCS, addr, "totalSupply()", tag))
            t["decimals"], t["total_supply"] = dec, sup
            t["fresh_balance"] = as_int(read(ETH_RPCS, addr, "balanceOf(address)", tag, pad(FRESH)))
            say(f"    on chain: name='{t['name']}' symbol='{t['symbol']}' supply={(sup or 0) / 10 ** (dec or 0):,.2f}")
            holders, how = find_holders(addr, tag, head)
            t["holder_source"] = how
            say(f"    holders found with a balance: {len(holders)} (from {how})")
            if len(holders) < 2:
                say("    fewer than two holders found: no control possible, token not scored"); continue
            for i, h in enumerate(holders[:5]):
                other = holders[(i + 1) % len(holders)]["address"]
                amt = min(h["balance"], 10 ** (dec or 0))
                row = {"holder": h["address"], "holder_is_contract": h["is_contract"], "control_recipient": other, "amount_raw": amt}
                row["fresh"], row["fresh_reason"] = simulate(addr, h["address"], FRESH, amt, tag)
                row["control"], row["control_reason"] = simulate(addr, h["address"], other, amt, tag)
                row["too_much"], row["too_much_reason"] = simulate(addr, h["address"], other, h["balance"] + 1 + 10 ** (dec or 0), tag)
                row["counts"] = row["control"] == "accepted" and row["too_much"] == "refused" and row["fresh"] != "unknown"
                t["rows"].append(row)
                say(f"    holder {h['address'][:10]}.. : new wallet={row['fresh']}  other holder={row['control']}  too much={row['too_much']}  counts={row['counts']}"
                    + (f"  [{row['fresh_reason'][:70]}]" if row["fresh"] == "refused" else ""))
            good = [r for r in t["rows"] if r["counts"]]
            t["scored"] = len(good)
            t["fresh_accepted"] = sum(r["fresh"] == "accepted" for r in good)
            t["fresh_refused"] = sum(r["fresh"] == "refused" for r in good)
            say(f"    RESULT {name}: of {t['scored']} usable holders, new wallet accepted {t['fresh_accepted']}, refused {t['fresh_refused']}")
        except Exception as x:
            t["error"] = str(x)[:200]; say(f"    [ERROR] {t['error']}")

def part_b():
    say("\n=== B. Rayls mainnet snapshot ===")
    r = {"tokens": []}; OUT["rayls"] = r
    try:
        r["chain_id"] = int(rpc(RAYLS_RPCS, "eth_chainId", []), 16)
        r["block"] = int(rpc(RAYLS_RPCS, "eth_blockNumber", []), 16)
        say(f"  chain id {r['chain_id']} (documented: {RAYLS_CHAIN_ID}), head block {r['block']:,}")
    except Exception as x:
        r["rpc_error"] = str(x)[:200]; say(f"  [RPC ERROR] {r['rpc_error']}")
    try:
        url, pages = f"{RAYLS_EXPLORER}/tokens", 0
        while url and pages < 20:
            j = get(url); pages += 1
            for it in j.get("items", []):
                r["tokens"].append({"address": it.get("address_hash") or it.get("address"), "name": it.get("name"), "symbol": it.get("symbol"), "type": it.get("type"),
                                    "holders": it.get("holders_count") or it.get("holders"), "supply": it.get("total_supply"), "decimals": it.get("decimals")})
            n = j.get("next_page_params")
            url = (f"{RAYLS_EXPLORER}/tokens?" + "&".join(f"{k}={'' if v is None else urllib.request.quote(str(v).lower() if isinstance(v, bool) else str(v))}" for k, v in n.items())) if n else None
        r["explorer_pages"], r["explorer_list_complete"] = pages, url is None
        for t in r["tokens"][:150]:
            code = None
            try: code = rpc(RAYLS_RPCS, "eth_getCode", [t["address"], "latest"])
            except Exception: pass
            t["code_bytes_from_rpc"] = None if code is None else (len(code) - 2) // 2
        say(f"  tokens listed by explorer.rayls.com: {len(r['tokens'])} (complete list: {r['explorer_list_complete']})")
        for t in r["tokens"][:40]:
            say(f"    {str(t['symbol'])[:12]:12} {str(t['name'])[:34]:34} {str(t['type'])[:8]:8} holders={t['holders']}")
        say("  Note: a name missing here says nothing about private Rayls networks, which this public explorer does not cover.")
    except Exception as x:
        r["explorer_error"] = str(x)[:200]; say(f"  [EXPLORER ERROR] {r['explorer_error']}")

def part_c(folder):
    say("\n=== C. Copies of the RWA.xyz pages ===")
    OUT["pages"] = {}
    with zipfile.ZipFile(os.path.join(folder, "pages.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for k, url in PAGES.items():
            try:
                data = get(url, as_json=False)
                z.writestr(k + ".html", data)
                OUT["pages"][k] = {"url": url, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "saved_utc": now()}
                say(f"  saved {k}: {len(data):,} bytes")
            except Exception as x:
                OUT["pages"][k] = {"url": url, "error": str(x)[:120]}; say(f"  {k}: could not save ({str(x)[:80]}). Screenshot it instead.")

def selftest():
    global TRANSPORT
    A = lambda n: "0x" + format(n, "040x")
    open_t, gated = low(TOKENS["PAXG"][0]), low(TOKENS["USTB"][0])
    holders = [A(0x111), A(0x222), A(0x333)]
    def T(u, m, p):
        if m == "GET":
            if "/holders" in u: return {"items": [{"address": {"hash": h, "is_contract": False}} for h in holders]}
            raise RuntimeError("no network")
        if m == "eth_chainId": return "0x1"
        if m == "eth_blockNumber": return hex(9_000_000)
        if m == "eth_getTransactionCount": return "0x0"
        if m == "eth_getCode": return "0x"
        if m == "eth_getLogs": return []
        d, to, frm = p[0]["data"], low(p[0]["to"]), p[0].get("from")
        if d.startswith(selector("balanceOf(address)")): return "0x" + num(0 if d[-40:] == FRESH[2:] else 5 * 10 ** 18)
        if d.startswith(selector("decimals()")): return "0x" + num(18)
        if d.startswith(selector("totalSupply()")): return "0x" + num(10 ** 21)
        if d.startswith(selector("name()")) or d.startswith(selector("symbol()")): return "0x" + num(32) + num(3) + b"TKN".hex().ljust(64, "0")
        if d.startswith(selector("transfer(address,uint256)")):
            dest, amt = "0x" + d[34:74], int(d[74:], 16)
            if amt > 5 * 10 ** 18: raise Reverted("balance too low")
            if to == gated and dest not in holders: raise Reverted("recipient not on allowlist")
            return "0x" + num(1)
        raise RuntimeError(m)
    TRANSPORT = T
    part_a()
    t = OUT["eth"]["tokens"]
    assert t["PAXG"]["scored"] == 3 and t["PAXG"]["fresh_accepted"] == 3 and t["PAXG"]["fresh_refused"] == 0, t["PAXG"]
    assert t["USTB"]["scored"] == 3 and t["USTB"]["fresh_accepted"] == 0 and t["USTB"]["fresh_refused"] == 3, t["USTB"]
    assert t["USTB"]["rows"][0]["fresh_reason"] == "recipient not on allowlist"
    assert reason_of({"data": "0x08c379a0" + num(32) + num(2) + b"no".hex().ljust(64, "0")}) == "Error: no"
    say("\nSELFTEST OK: open and gated tokens are told apart on made-up data (no live network tested)")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--selftest", action="store_true"); ap.add_argument("--out", default="rwa_out"); a = ap.parse_args()
    me = hashlib.sha256(open(__file__, "rb").read()).hexdigest()
    OUT.update({"started_utc": now(), "script_sha256": me})
    say(f"RWA transfer check started {OUT['started_utc']} | script sha256 {me}")
    if a.selftest:
        selftest(); return 0
    os.makedirs(a.out, exist_ok=True)
    for f in (part_a, part_b, lambda: part_c(a.out)):
        try: f()
        except Exception as x:
            say(f"[ERROR] {str(x)[:300]}"); OUT.setdefault("errors", []).append(str(x)[:300])
    OUT["finished_utc"] = now()
    stamp = OUT["started_utc"].replace(":", "")
    jp, tp = os.path.join(a.out, f"rwa_check_{stamp}.json"), os.path.join(a.out, f"results_{stamp}.txt")
    with open(jp, "w") as f: json.dump(OUT, f, indent=1, sort_keys=True)
    say(f"\nFinished {OUT['finished_utc']}")
    with open(tp, "w") as f: f.write("\n".join(LOG) + "\n")
    print("\nFILES TO SEND, with their sha256:")
    for p in (tp, jp, os.path.join(a.out, "pages.zip")):
        if os.path.exists(p): print(hashlib.sha256(open(p, "rb").read()).hexdigest(), " ", p)
    return 0

if __name__ == "__main__":
    sys.exit(main())
