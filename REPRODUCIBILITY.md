Reproducibility Guide — RWA Transferability Evidence

Repository: "jerome-66/rwa-transferability-evidence" (https://github.com/jerome-66/rwa-transferability-evidence)
Evidence snapshot: 23 December 2026
Corrected script: "rwa_check_fixed.py"
Research scope: Ethereum token transfer simulations, public Rayls mainnet explorer snapshot, and RWA.xyz asset-page captures.

---

1. Research objective

This project examines whether selected tokenized real-world assets classified as Distributed by RWA.xyz accept simulated transfers from existing holders to a newly generated wallet.

It also records a contemporaneous snapshot of token records listed by the public Rayls mainnet explorer.

The investigation distinguishes between:

- RWA.xyz classifications and published transfer-policy descriptions.
- Independently observed Ethereum call-simulation outcomes.
- Public Rayls explorer and RPC observations.
- Interpretations and limitations.

A Distributed classification is not treated as proof of unrestricted or permissionless transferability.

2. Evidence package

The repository contains the following original research files:

File| Purpose
"rwa_check_fixed.py"| Corrected research and collection script
"RWA_FINAL_RESULTS_235022.txt"| Human-readable execution log
"RWA_FINAL_DATA_235022.json"| Machine-readable research results
"RWA_FINAL_PAGES_235022.zip"| Eight captured HTML pages
"RWA_ASSET_HASH_REGISTER_20261224.txt"| SHA-256 integrity register
"SNAPSHOT_ARCHIVE.md"| Snapshot archive description

The Python script's SHA-256 is:

"688fabdd98b9f0c7809729c7dec178f84c1bcc78ab1807545daaad0171ac3f8c"

3. Software and dependencies

The original script uses Python's standard library.

No third-party Python packages are required.

The original research environment included:

- Android Termux
- Python 3
- Internet connectivity
- Access to the configured public RPC and explorer endpoints

The script does not require a private key or wallet credentials.

4. Data sources and endpoints

Ethereum

The script uses the following public RPC endpoints:

- "https://ethereum-rpc.publicnode.com"
- "https://eth.drpc.org"
- "https://1rpc.io/eth"
- "https://rpc.mevblocker.io"

Explorer endpoint:

"https://eth.blockscout.com/api/v2"

The script checks that the Ethereum chain ID is "1".

Rayls public mainnet

RPC endpoint:

"https://mainnet-rpc.rayls.com/"

Explorer endpoint:

"https://explorer.rayls.com/api/v2"

Expected chain ID:

"72957"

The Rayls section records the public explorer's token list, pagination status, chain ID and block height. It does not inspect private Rayls Sovereign networks.

RWA.xyz

The script captures these eight pages:

1. Networks
2. Tokenized asset framework
3. USTB
4. USYC
5. OUSG
6. USDY
7. PAXG
8. BUIDL

The captured HTML files are stored in "RWA_FINAL_PAGES_235022.zip".

5. Ethereum simulation methodology

Six Ethereum token contracts were examined:

- USTB
- USYC
- OUSG
- USDY
- PAXG
- BUIDL

The script identifies existing holders using the Blockscout holder endpoint. If that method does not provide enough candidates, it attempts to identify holders through recent ERC-20 Transfer logs.

It checks token balances at the selected block and samples up to five usable holder paths per asset.

For each sampled holder, it performs three "eth_call" simulations:

A. Fresh-wallet test

Simulates a transfer to:

"0xc9dc7a94d533274fdffdc5aff70f3fa96ed923d1"

B. Existing-holder control

Simulates a transfer to another sampled existing holder.

C. Oversized sanity test

Simulates a transfer amount exceeding the sampled holder's available balance.

The tested amount for the fresh-wallet and control calls is the lesser of the holder's balance and one whole token, expressed in the token's smallest units.

A row counts as usable only when:

- The existing-holder control is accepted.
- The oversized sanity call is refused.
- The fresh-wallet call does not return an unknown result.

The script uses "eth_call". It does not sign, broadcast or execute transactions.

No actual tokens were transferred.

6. Historical block references

The original recorded Ethereum block references were:

Asset| Block
USTB| 26,696,459
USYC| 26,696,461
OUSG| 26,696,463
USDY| 26,696,464
PAXG| 26,696,466
BUIDL| 26,696,468

These are the historical blocks recorded in the original JSON evidence.

Important reproducibility limitation: The current script's live mode obtains the current Ethereum block height and subtracts eight for each token. It does not accept the historical block numbers above as command-line overrides.

Consequently, running the original script again will produce a new observation at later block heights. Exact historical replay requires a separate replay implementation or a modified version supporting explicit block overrides, together with an RPC provider that retains historical state.

The original script should remain unchanged so its recorded hash remains valid.

7. Recorded Ethereum findings

At the recorded historical blocks, the fresh-wallet simulations produced:

Asset| Fresh-wallet acceptance
USTB| 0/5
USYC| 0/5
OUSG| 0/5
USDY| 5/5
PAXG| 5/5
BUIDL| 0/5

The existing-holder control was accepted in all five sampled paths for each asset.

Observed refusal information included:

- USTB: custom error selector "0xc397ba60"
- USYC: custom error selector "0x7f63bd0f"
- OUSG: "CashKYCSenderReceiver: to address must be KYC'd to receive tokens"
- BUIDL: "Wallet not in registry service"

The two unknown custom-error selectors must not be assigned meanings without verified ABI or contract source evidence.

These results describe the tested paths and historical blocks only. They do not establish universal transfer policies for every holder or transaction.

8. RWA.xyz classification snapshot

The captured classifications were:

Asset| Classification| Captured transfer description
USTB| Distributed| Transferable within whitelist
USYC| Distributed| Transferable within whitelist
OUSG| Distributed| Transferable within whitelist
USDY| Distributed| Transferable without restrictions
PAXG| Distributed| Transferable with blacklist
BUIDL| Distributed| Transferable within whitelist

These descriptions represent the saved 23 December 2026 snapshot. They are not claims about the current live website.

The HTML hashes identify the archived page contents, not the present-day contents of RWA.xyz.

9. Rayls public mainnet methodology

The Rayls section uses the configured public RPC to retrieve:

- Chain ID
- Current head block
- Contract code information where available

It also retrieves the public explorer's token records using paginated API requests.

The corrected pagination logic converts Boolean query parameters to lowercase before URL encoding. This addresses the earlier pagination issue involving Boolean values such as "False".

The recorded snapshot reported:

- Chain ID: "72957"
- Head block: "17,077,431"
- Token records: "67"
- Explorer pages: "2"
- Complete explorer list: "true"
- Unique contract addresses: "67"

The records include test/mock, bridged and NFT entries. They should not all be described as production RWA assets.

The public explorer results do not establish the state of private Rayls Sovereign deployments.

10. Reproduction commands

In Termux, install Python if it is not already available:

pkg update
pkg install python

Download or clone this repository, then enter its directory.

Run the offline self-test:

python rwa_check_fixed.py --selftest

Expected final message:

SELFTEST OK

This test uses fabricated data. It checks the script's logic; it does not independently verify live-chain results.

Run a new live observation:

python rwa_check_fixed.py --out rwa_out

The script creates timestamped JSON and TXT outputs and a "pages.zip" archive in the selected output directory.

Validate the JSON syntax:

python -m json.tool RWA_FINAL_DATA_235022.json > /dev/null

Test the snapshot ZIP:

unzip -t RWA_FINAL_PAGES_235022.zip

List the archive contents:

unzip -l RWA_FINAL_PAGES_235022.zip

Verify the principal evidence hashes:

sha256sum \
rwa_check_fixed.py \
RWA_ASSET_HASH_REGISTER_20261224.txt \
RWA_FINAL_DATA_235022.json \
RWA_FINAL_RESULTS_235022.txt \
RWA_FINAL_PAGES_235022.zip

Compare the resulting hashes against the published integrity register.

11. Integrity verification

The following SHA-256 values were independently checked against the files downloaded from the public GitHub repository.

File| SHA-256
"rwa_check_fixed.py"| "688fabdd98b9f0c7809729c7dec178f84c1bcc78ab1807545daaad0171ac3f8c"
"RWA_ASSET_HASH_REGISTER_20261224.txt"| "3727f51f4ddf4f97ad5fb4e1e26f782b6763a92b5b01823cbd13d46738664a81"
"RWA_FINAL_DATA_235022.json"| "e675a6f1bb573e93ce0869b78dde2df11a69debc106cef98869a56715e8c2f52"
"RWA_FINAL_RESULTS_235022.txt"| "54e868cc2fb8d248fa832081498db121447d0c0a0a5f0ecf72c840fd42aa2151"
"RWA_FINAL_PAGES_235022.zip"| "e9d39652b07057f6660896d74b5949bd398853f5905c166f261a6d6112dedc4a"

All five published files matched their original local SHA-256 values during remote verification.

12. Limitations and interpretation

This evidence package has several important limitations:

1. Ethereum findings are based on up to five usable holder paths per asset.
2. "eth_call" results are simulations, not completed transfers.
3. Unknown custom-error selectors remain undecoded.
4. An oversized transfer refusal does not establish a transfer cap or compliance restriction.
5. A fresh-wallet refusal does not independently establish the full eligibility or onboarding process.
6. Historical state reproduction requires explicit block support and suitable historical RPC access.
7. RWA.xyz classifications reflect saved historical HTML pages.
8. The Rayls evidence covers the public mainnet explorer only.
9. The offline self-test uses fabricated data and is not proof of live-chain correctness.

The results should therefore be interpreted as a reproducible, bounded technical observation rather than a universal statement about the transferability, legal status or compliance of the assets examined.

---

13. Repository

Public evidence repository:

https://github.com/jerome-66/rwa-transferability-evidence

The original script, research outputs, snapshot archive and integrity register are preserved in the repository. This document supplements those original artifacts; it does not replace or modify them.
