"""Fixed, synthetic classroom evidence. No network or k6 binary required."""
from pathlib import Path
import csv,sys
BASE=Path(__file__).resolve().parent
stages=['dashboard','ledger','schedule','recovery']
def data(file):
 with (BASE/file).open() as f: rows=list(csv.DictReader(f))
 if len(set(r['job'] for r in rows))!=len(rows): raise ValueError('Duplicate job')
 return rows
plan={r['job']:int(r['due_ms']) for r in data('plan.csv')}
records=data('export.csv')
receipts={r['job']:int(r['receipt_ms']) for r in records}
if len(plan)!=12 or len(receipts)!=9 or not receipts.keys()<=plan.keys():raise ValueError('Check the evidence files')
def verdict(schedule,observed,unstarted=()):
 unstarted=set(unstarted)
 if not (set(observed)|unstarted)<=set(schedule) or unstarted&set(observed):raise ValueError('Conflicting evidence')
 gaps=[v-schedule[k] for k,v in observed.items()]
 if any(x<0 for x in gaps): raise ValueError('Receipt before due')
 if unstarted or any(x>=300 for x in gaps):return 'fail'
 return 'pass' if len(observed)==len(schedule) else 'unknown'
def marker(i):return BASE/('.done-'+stages[i])
def verified(i):return all(marker(n).is_file() and marker(n).read_text()==stages[n] for n in range(i+1))
def ask(prompt,answer,hint):
 while input(prompt+' ').strip().lower()!=str(answer):
  print('Try again. '+hint)
def judge(p,r,ns=()):
 ask('Verdict [pass/fail/unknown]?',verdict(p,r,ns),'One proved violation settles the run. A pass requires all twelve.')
def run(i):
 if not verified(i-1): print('Finish the preceding stage first.');return 1
 p=plan.copy();r=receipts.copy()
 print('Run R17.' if i<2 else 'Hypothetical run H17.')
 print('Every planned job must finish in under 300 ms from due time.')
 print('A confirmed non-start violates the rule. Decide from the available evidence.')
 if i==0:
  print('Job   Due   Receipt   HTTP ms   Status')
  by={v['job']:v for v in records}
  for k,t in p.items():
   v=by.get(k,{})
   print('%s %5d %9s %9s %8s'%(k,t,v.get('receipt_ms','-'),v.get('http_ms','-'),v.get('status','-')))
  ask('How many planned jobs lack a receipt?',len(p)-len(r),'Compare IDs with the schedule.')
  ask('J09 elapsed ms?',r['J09']-p['J09'],'Subtract the scheduled time from receipt.')
  judge(p,r)
  ask('Authorize now [yes/no]?','no','The policy requires proof for all jobs.')
  ask('A rerun takes 12 minutes. Review takes 5 more. Latest start before a 16:00 deadline [HH:MM, equality allowed]?','15:43','Reserve both intervals.')
  print('Preserve R17. Record a decision and a next action before opening the ledger.')
 else:
  r['J10']=950
  print('Receipt for J10 = 950 ms. J01-J09 passed. J11 and J12 are initially missing.')
  if i==1:
   print('Signed due time for J10 = 650 ms.')
   ask('J10 elapsed ms?',r['J10']-p['J10'],'Use receipt minus due.')
   judge(p,r)
   ask('Can two timely receipts reverse this verdict [yes/no]?','no','Every planned job must pass.')
  else:
   print('Separate hypothetical schedule. J10 was due at 651 ms. Never edit R17.')
   p['J10']=651
   if i==2:
    judge(p,r)
    ask('Latest passing integer receipt time for J11 due at 800 ms?',p['J11']+299,'The bound is strict.')
    ask('Latest passing integer receipt time for J12 due at 950 ms?',p['J12']+299,'Equality is late.')
   else:
    print('Alternative A adds J11 at 1099 and J12 at 1249 ms.')
    judge(p,dict(r,J11=1099,J12=1249))
    print('Alternative B instead adds J11 at 1099 and independent confirmation J12 never started.')
    judge(p,dict(r,J11=1099),['J12'])
    print('A missing export row alone cannot establish a non-start.')
 marker(i).write_text(stages[i])
 print('Stage complete.');return 0
def main(args):
 if args==['reset']:
  for i in range(len(stages)):marker(i).unlink(missing_ok=True)
  return 0
 if len(args)==2 and args[0]=='verify' and args[1] in stages:return int(not verified(stages.index(args[1])))
 if len(args)==1 and args[0] in stages:return run(stages.index(args[0]))
 print('Choose dashboard, ledger, schedule, recovery or reset.');return 2
if __name__=='__main__':
 try:sys.exit(main(sys.argv[1:]))
 except (EOFError,KeyboardInterrupt):sys.exit('Stopped. Repeat this stage to resume.')
