# Filing Note companion acceptance for desk 0.2.0

This audit covers the changes from desk 0.1.0, including their contracts with the released workbook. Use fictional records and isolated host homes. The package check measures the authoring kit. The workbook verifier independently exercises what an owner sees. The two receipts must identify the same package digest.

| Invariant | Counterexample or acceptance check |
| --- | --- |
| The existing skill works without the reader. | Workbook 0.4.0 ships the filing writer and private note. Its release tree has neither Board command. Read both language guides and the skill with the extension missing, declined, disabled or below its minimum. |
| A caller receives the same machine handoff. | Run the filing evaluations for missing, partial and adjudicated records, wrong scope, amendments and the exact response. The installed sibling consumer must resolve the same producer and scope checker. |
| The companion declares its separate minimum. | The npm manifest and lock declare `engines.workbook >=0.5.1`. The guiding skill checks the workbook release before offering install. The released host enforces API 1, filing-review records and the filing-reviews slot. It does not interpret the new version field. |
| Discovery works in a multi-extension repository. | Add a second ID. Then duplicate or remove the filing ID, or provide an invalid sibling path. A separate desk plugin patch can retain the same extension version. |
| Both native hosts install the requested release. | Make the default branch differ from the candidate tag. Compare the complete installed payload with the requested tag, including manifests, attribution and license files. A separate candidate rehearsal adds a synthetic caller and follows its handoff and companion README links in each host. Reject linked cache members even if the bytes match. |
| Identity, ownership and text survive packaging. | Check filing-note ID, version, both license choices, portdive authorship, @holgo99 ownership and maintenance, both modes, English and German, and the five seat packets. Exercise empty, duplicate and excessive contacts and a control character. |
| Portable paths are unambiguous and the two package manifests use strict JSON. | Reject case-colliding directory prefixes, file/directory conflicts and reserved filenames. Reject malformed UTF-8 and duplicate JSON members in `package.json` and `board.json`. Check the changelog as strict UTF-8. Compare source, installed and Git-tree content digests. |
| TypeScript is the reproducible authoring source. | Rebuild from a clean portable copy, compare exact board.json bytes, reverse the answer/evidence order and supply a field belonging to another seat. Failed builds preserve the previous definition. |
| Evidence describes the bytes checked. | Exercise committed, edited and standalone sources. CI requires its exact checkout SHA. An installed copy can emit a digest without a commit witness. Re-read the inventory after author checks. |
| Private records and owner decisions retain their scope. | In the released host, exercise pending, signed and reopened reviews in Real and Simulated. Verify seat visibility, the prior round, authorized evidence, and decisions scoped to the mode and round. |
| The Board is an offline projection. | Rebuild after deleting the HTML, refresh through a Git hook, check the resource surface, localized labels and coexistence with a second filing reader. Disable and remove the reader and compare the underlying journal. |
| Updates preserve owner control. | Inspect the changelog and digest from the stored source. Exercise a synthetic successor, an edited local copy, rollback and removal. The base skill does not install or enable its companion. |
| CI distinguishes development, candidate and publication. | Draft PRs skip runners. Ready and tag jobs check the author kit. Native candidate installs use a disposable tag. The publication path separately verifies GitHub's signed tag against the checked-out commit. |

## Reproduce

From the skills checkout, run the marketplace tests, filing evaluations and native rehearsal.

```sh
python3 -B -m unittest -v test_marketplace
python3 -B -m unittest discover -v -s evals/filing-note
python3 -B verify_install.py
```

Run the following in a POSIX shell. Set `SKILLS_REPO` to the absolute path of
the reviewed skills checkout and `WORKBOOK` to the absolute path of the authorized
workbook-v0.5.1 checkout. The receipt files go outside both checkouts. Accept
the run only if the final comparison succeeds.

```sh
(
  set -eu
  SKILLS_COMMIT=$(git -C "$SKILLS_REPO" rev-parse HEAD)
  RECEIPTS=$(mktemp -d)
  cd "$SKILLS_REPO/plugins/desk/extensions/filing-note"
  npm ci --ignore-scripts
  npm run --silent evidence -- --expect-commit "$SKILLS_COMMIT" > "$RECEIPTS/author.json"
  cd "$WORKBOOK"
  python3 -B scripts/verify_board_extension.py "$SKILLS_REPO" --ref "$SKILLS_COMMIT" --id filing-note > "$RECEIPTS/host.json"
  python3 - "$RECEIPTS" <<'PYTHON'
import json
from pathlib import Path
import re
import sys

receipts = Path(sys.argv[1])
author = json.loads((receipts / "author.json").read_text(encoding="utf-8"))
host = json.loads((receipts / "host.json").read_text(encoding="utf-8"))
digest = author["digest"]
if host["passed"] is not True or not re.fullmatch(r"[0-9a-f]{64}", digest) or host["digest"] != digest:
    sys.exit("Host verification failed or the package digests differ.")
print(f"Verified package {digest}. Receipts in {receipts}")
PYTHON
)
```

The host reports eleven applicable checks. Its Real-exclusion test applies to packages restricted to Simulated. This reader supports both modes. Actual GitHub signature verification for v0.2.0 requires the published tag.
