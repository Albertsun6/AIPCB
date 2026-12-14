"""Conditional steady-state screen only. The main 4 V load includes subsequent PMIC losses."""
import csv,sys,hashlib
from pathlib import Path
from math import isclose
a0=Path(__file__).resolve().parents[1]/'rk3588-a0'
if hashlib.sha256((a0/'budget.py').read_bytes()).hexdigest()+'  budget.py' not in (a0/'SHA256SUMS').read_text().splitlines():
    raise ValueError('changed circuit model')
sys.path.insert(0,str(a0))
from budget import feed

def pair(rt,rb,t):
    return .6*(1+rt*(1+t)/rb/(1-t))
def screen(p4,aux,r,corner,eff=.90):
    # The auxiliary load branches off before the 5 V to converter 2 connection.
    v5,v4=pair(47,6.2,corner),pair(47,8.2,corner)
    z=feed(v5,r,p4,eff)
    if isinstance(z,str):return (z,)
    vi,i_in2,loss_r,loss_2=z
    i_out2=p4/v4
    i_out1=i_in2+aux
    loss_1=v5*i_out1*(1/eff-1)
    if not isclose(v5*i_out1/eff,p4+v5*aux+loss_r+loss_1+loss_2,abs_tol=.001):
        raise ValueError('double-counted or omitted load')
    flags=[]
    if vi<4.5 or vi>26:flags.append('U2_OUTSIDE_IC_VIN')
    if not 5.5<vi<26:flags.append('CHECK_DRAWING_VIN')
    if i_out1>8:flags.append('U1_OVER_8A')
    if i_out2>8:flags.append('U2_OVER_8A')
    if i_out2>6:flags.append('CHECK_L5002_6A_LABEL')
    return tuple(round(v,4) for v in (v5,v4,vi,i_out1,i_out2,loss_1,loss_r,loss_2))+('+'.join(flags),)

if __name__=='__main__':
    out=csv.writer(sys.stdout,lineterminator='\n')
    out.writerow('assumed_4V_W,aux_A,link_ohm,divider_corner,V1,V2,Vin2,Iout1_A,Iout2_A,loss1_W,link_W,loss2_W,checks'.split(','))
    for p4,aux,r in [(20,0,.03),(20,2,.03),(24,0,.03),(25,3,.03),(20,0,.15)]:
        for corner in (-.01,0,.01):
            result=screen(p4,aux,r,corner)
            out.writerow([p4,aux,r,corner,*result])
    def held(load,aux,r,c,flag):
        return flag in screen(load,aux,r,c)[-1].split('+')
    if not (held(24,0,.03,-.01,'CHECK_L5002_6A_LABEL') and
            not held(24,0,.03,0,'CHECK_L5002_6A_LABEL') and
            held(25,3,.03,0,'U1_OVER_8A') and not held(25,0,.03,0,'U1_OVER_8A') and
            held(20,0,.15,0,'U2_OUTSIDE_IC_VIN') and not held(20,0,.03,0,'U2_OUTSIDE_IC_VIN') and
            screen(20,0,.5,0)==('NO_DC_SOLUTION',)):
        raise ValueError('lost counterexample')
