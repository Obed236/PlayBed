"""Measure /jeux with synthetic, in-memory metadata. Never publish this fixture."""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time


def measure(count):
    with tempfile.TemporaryDirectory() as temp:
        os.environ.update(PLAYBED_SQLITE_PATH=str(Path(temp) / "bench.db"), DATABASE_URL="", SECRET_KEY="benchmark-only", SESSION_COOKIE_SECURE="0")
        from app import app, GAMES
        # The 101 real titles remain; inject only enough dummy metadata to
        # reach the requested scale. No game code or production data is used.
        from catalog_routes import party_library
        with app.test_request_context():
            real = sum(bool(g.get("curated")) for g in GAMES.values()) + len(party_library())
        for i in range(max(0,count-real)):
            GAMES[f"test-benchmark-{i}"] = dict(
                name=f"Épreuve fictive {i}", tag="Synthétique", emoji="T",
                description="Metadata benchmark only", short="Test uniquement",
                modes=["solo"], mode_label="Solo", curated=True,
                play_url="/start/ludo", rules_url="/jeux/ludo")
        client=app.test_client()
        client.get("/health")
        baseline = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        measurements = {}
        for path in ("/jeux", "/jeux?page=2", "/jeux?q=epreuve", "/"):
            start=time.perf_counter()
            response=client.get(path)
            elapsed=time.perf_counter()-start
            assert response.status_code == 200,(path,response.status_code)
            measurements[path]={"seconds":round(elapsed,4),"bytes":len(response.data),"cards":response.text.count("data-game-card")}
        print(json.dumps({"total": max(real,count),"synthetic":max(0,count-real),"baseline_mib":round(baseline,2),"peak_mib":round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024,2),"requests":measurements}))


if __name__ == "__main__":
    if len(sys.argv)>1:
        measure(int(sys.argv[1]))
    else:
        for count in (100,1000,10000,33600):
            subprocess.run([sys.executable,__file__,str(count)],check=True)
