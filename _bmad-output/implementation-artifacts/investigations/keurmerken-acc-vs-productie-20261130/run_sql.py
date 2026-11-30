# Read-only: voert stdin-SQL uit in een READ ONLY transactie, print pipe-gescheiden.
import os, sys, psycopg2
sql = sys.stdin.read()
c = psycopg2.connect(os.environ["DATABASE_URL"]); c.set_session(readonly=True)
cur = c.cursor(); cur.execute(sql)
print("|".join(d[0] for d in cur.description))
for r in cur.fetchall(): print("|".join("" if v is None else str(v) for v in r))
