"""
R2 publisher tests: SigV4 known-answer vector, selective (delta) upload, redirects excluded from pages/,
private prefix separation, rollback restores the exact previous release.
"""
import datetime
import json
import os
import shutil
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "scripts", "deploy"))
import r2_publish as rp  # noqa: E402

results = []


def check(name, cond, detail=""):
    results.append((name, "PASS" if cond else "FAIL", detail))


def test_sigv4_vector():
    # AWS documented SigV4 example (IAM ListUsers, 2015-08-30T12:36:00Z, us-east-1).
    hdrs = rp.sign_v4(
        "GET", "iam.amazonaws.com", "/", "Action=ListUsers&Version=2010-05-08",
        {"Content-Type": "application/x-www-form-urlencoded; charset=utf-8"}, b"",
        "AKIDEXAMPLE", "wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY", "us-east-1", "iam",
        datetime.datetime(2015, 8, 30, 12, 36, 0, tzinfo=datetime.timezone.utc),
    )
    sig = hdrs["Authorization"].split("Signature=")[1]
    check("SigV4 matches AWS published test vector", sig == "5d672d79c15b13162d9279b0855cfba6789a8edb4c82c400e06b5924a6f2b5d7", sig)


def main():
    test_sigv4_vector()
    tmp = tempfile.mkdtemp(prefix="zoiris_r2_test_")
    try:
        bucket = rp.LocalBucket(tmp)
        objs, manifest = rp.desired_objects()
        check("no redirect stub HTML uploaded as pages", not any(k == "pages/daphne/index.html" for k in manifest), "")
        check("redirect map present", "config/redirects.json" in manifest)
        check("homepage mapped to pages/index.html", "pages/index.html" in manifest)
        check("404 mapped to pages/404.html", "pages/404.html" in manifest)
        check("assets shared under static/ (single copy)", "static/assets/css/base.css" in manifest and sum(1 for k in manifest if k.endswith("base.css")) == 1)
        check("dashboard only under private/", all(not k.startswith(("pages/serp", "static/serp")) for k in manifest) and any(k.startswith("private/serp-command-center/") for k in manifest))

        p1 = rp.publish(bucket, release_id="R1")
        check("first publish uploads everything", p1["upload"] == p1["objects_total"], json.dumps(p1))
        p2 = rp.publish(bucket, release_id="R2")
        check("unchanged republish uploads 0 objects", p2["upload"] == 0 and p2["delete"] == 0, json.dumps(p2))

        # Simulate a content change in one page + a removed page by editing the bucket's manifest view:
        home_key = "pages/index.html"
        original_home = bucket.get(home_key)
        page_file = objs[home_key]
        backup = open(page_file, "rb").read()
        try:
            with open(page_file, "ab") as f:
                f.write(b"<!-- release R3 change -->")
            p3 = rp.publish(bucket, release_id="R3")
            check("one changed page -> exactly 1 upload", p3["upload"] == 1, json.dumps(p3))
            check("changed bytes live after publish", bucket.get(home_key).endswith(b"<!-- release R3 change -->"))
            rb = rp.rollback(bucket, "R3")
            check("rollback restores previous bytes exactly", bucket.get(home_key) == original_home, json.dumps(rb))
            cur = json.loads(bucket.get("manifests/current.json"))
            check("rollback restores previous manifest", cur.get(home_key) == rp.sha256(original_home))
        finally:
            with open(page_file, "wb") as f:
                f.write(backup)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for r in results:
        print(f"[{r[1]}] {r[0]}" + (f" :: {r[2]}" if r[2] and r[1] == "FAIL" else ""))
    failed = [r for r in results if r[1] == "FAIL"]
    print(f"\nR2 publisher tests: {len(results) - len(failed)}/{len(results)} passed")
    return not failed


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
