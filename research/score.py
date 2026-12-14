"""Pre-trial weights, scores, challenges. Python 3, no dependencies."""
from itertools import product
from collections import Counter
weights = (15,15,10,15,10,10,15,5,5)
ratings = {
 'atopile': (4,4,4,4,4,4,4,4,2),
 'Flux':    (4,4,4,4,4,5,3,2,2),
 'Quilter': (0,0,5,5,4,2,2,4,4),
 'JARVIS':  (4,3,2,2,3,2,4,0,2)}
def scores(w=weights, data=ratings):
    return {k:round(20*sum(x*y for x,y in zip(w,v))/sum(w),3) for k,v in data.items()}
def winners(s):
    return '+'.join(k for k in s if s[k]==max(s.values()))
assert sum(weights)==100 and all(len(row)==len(weights) and min(row)>=0 and max(row)<=5 for row in ratings.values())
print('base', scores())
for tag,w in [('no access cost', (15,15,10,15,10,10,15,0,5)),('manufacturing first',(15,15,10,15,10,20,5,5,5)),('layout only',(0,0,35,40,15,0,0,0,10))]:
    print(tag,scores(w))
changes=Counter()
for factors in product((.5,1,1.5),repeat=9):
    changes[winners(scores([x*y for x,y in zip(weights,factors)]))]+=1
print('independent weight grid',changes)
for key,index,delta in [('atopile',6,-1),('Flux',6,1),('atopile',3,-1),('Flux',7,2)]:
    data={k:list(v) for k,v in ratings.items()}
    data[key][index]+=delta
    print(key, index+1, delta, scores(data=data))
assert winners(scores())=='atopile'
assert winners(scores((15,15,10,15,10,20,5,5,5)))=='Flux'
assert winners(scores((0,0,35,40,15,0,0,0,10)))=='Quilter'
print('PASS: base, flipped manufacturing and layout rankings')
for label,changes,expect in [
 ('No extra prompt on fresh Flux project', [('Flux',6,4)], 'atopile+Flux'),
 ('Prior plus free Flux available', [('Flux',6,4),('Flux',7,4)], 'Flux'),
 ('Equal export support', [('atopile',5,5)], 'atopile'),
 ('Both require confirmation and access equal', [('atopile',6,3),('Flux',7,4)], 'Flux')]:
    d={k:list(v) for k,v in ratings.items()}
    for k,i,v in changes: d[k][i]=v
    s=scores(data=d)
    assert winners(s)==expect
    print('PASS',label,s)
