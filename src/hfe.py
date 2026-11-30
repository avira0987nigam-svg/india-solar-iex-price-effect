"""Fixed-effects helpers. Identical to hfe.py used for the paper (archive/original_scripts_2026-11-11/)."""
import numpy as np, pandas as pd
def absorb(M,g1,g2,iters=500,tol=1e-11):
    """Residualise columns of M (n x k) on two sets of fixed effects by alternating projections."""
    M=np.asarray(M,float).copy();
    if M.ndim==1: M=M[:,None]
    i1=pd.factorize(g1)[0]; i2=pd.factorize(g2)[0]; n1=i1.max()+1; n2=i2.max()+1
    c1=np.bincount(i1,minlength=n1)[:,None]; c2=np.bincount(i2,minlength=n2)[:,None]
    for _ in range(iters):
        old=M.copy()
        s=np.zeros((n1,M.shape[1])); np.add.at(s,i1,M); M-= (s/c1)[i1]
        s=np.zeros((n2,M.shape[1])); np.add.at(s,i2,M); M-= (s/c2)[i2]
        if np.abs(M-old).max()<tol: break
    return M
def resid_ctrl(y,x,C):
    """Given FE-absorbed y,x (1-d) and C (n x k) controls (already absorbed), residualise y and x on C."""
    if C is None or C.shape[1]==0: return y,x
    by=np.linalg.lstsq(C,y,rcond=None)[0]; bx=np.linalg.lstsq(C,x,rcond=None)[0]
    return y-C@by, x-C@bx
