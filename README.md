# RWA transferability and Rayls explorer evidence

## Scope
This evidence bundle records a historical RWA.xyz snapshot, simulated Ethereum transfer checks against a fresh recipient, and a public Rayls explorer snapshot. No signed transactions were broadcast and no funds were moved.

## Reproduction artifacts
- `rwa_check_fixed.py` — exact corrected script associated with the 2026-12-23T23:50:22Z–23:54:16Z run. SHA-256: `688fabdd98b9f0c7809729c7dec178f84c1bcc78ab1807545daaad0171ac3f8c`.
- `RWA_FINAL_RESULTS_235022.txt` — original run log.
- `RWA_FINAL_DATA_235022.json` — structured results.
- `RWA_FINAL_PAGES_235022.zip` — captured RWA.xyz HTML snapshots.
- `RWA_ASSET_HASH_REGISTER_20261224.txt` — original integrity register.

- `REPRODUCIBILITY.md` — detailed methodology, evidence sources and reproduction instructions.
,
## Important interpretation limits
The Ethereum checks used `eth_call` simulations, not broadcast transactions. Findings apply only to the sampled holder paths and pinned blocks; they do not establish universal transfer policy. The too-large amount checks are sanity checks, not proof of transfer caps. RWA.xyz's “Distributed” classification does not mean permissionless or unrestricted. The Rayls explorer snapshot is public-network evidence only; it does not establish conditions on private Rayls Sovereign networks. The 67 Rayls token records include test/mock assets, bridged assets and NFTs, so they must not all be described as production RWAs.

## Pagination correction
The corrected script encodes Boolean query values in lowercase before URL encoding. The earlier `e7d28ac9...` hash belongs to a different script and is not the script used for this corrected run. The corrected script hash is recorded above.

## Run metadata
- Corrected scan window: `2026-12-23T23:50:22Z` to `2026-12-23T23:54:16Z`.
- Ethereum pinned blocks: USTB `26696459`; USYC `26696461`; OUSG `26696463`; USDY `26696464`; PAXG `26696466`; BUIDL `26696468`.
- Rayls chain ID: `72957`; explorer head block: `17077431`.

## Hash verification
The hash register records the SHA-256 of the captured ZIP archive and each of the six HTML snapshots inside it.

Verify the archive using:

`sha256sum RWA_FINAL_PAGES_235022.zip`

Compare the result with the archive SHA-256 in `RWA_ASSET_HASH_REGISTER_20261224.txt`. Individual HTML snapshots can be checked after extracting the ZIP.

The corrected script SHA-256 is `688fabdd98b9f0c7809729c7dec178f84c1bcc78ab1807545daaad0171ac3f8c`.

## Further documentation
See the [Reproducibility Guide](REPRODUCIBILITY.md) for methodology, evidence sources, limitations and reproduction instructions.

## Reproducibility caveat
This bundle includes the exact script and captured outputs, but not the original full runtime environment, API credentials, or all endpoint configuration. Re-running against live endpoints may return different state and results.
