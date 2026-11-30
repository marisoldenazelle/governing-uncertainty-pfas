"""Robustness analyses and figures for the DH2027 long paper.
Run from the repository root: python dh2027_analysis.py  (writes dh2027_stats.json and fig_*.pdf/png)"""
import json, numpy as np, pandas as pd, statsmodels.formula.api as smf, matplotlib
from scipy.stats import fisher_exact, chi2_contingency
matplotlib.use('Agg'); import matplotlib.pyplot as plt
import os
ROOT=os.environ.get('REPO','.'); OUT=os.environ.get('OUT','.')
C=pd.read_csv(f'{ROOT}/data/processed/corpus_classified.csv',encoding='utf-8-sig',dtype=str)
G=pd.read_csv(f'{ROOT}/data/processed/gold_120.csv',encoding='utf-8-sig',dtype=str)
LEFT={'gauche','gauche_radicale','ecologiste'}; RIGHT={'droite','droite_radicale','centre'}
def prep(d,col):
    d=d[d[col].notna()&(d[col].str.strip()!='')].copy()
    d['bloc']=d.parti.map(lambda p:'left' if p in LEFT else 'right' if p in RIGHT else np.nan)
    return d
S={}
def fit(d,y,label,cluster=True):
    d=d.dropna(subset=['bloc']).copy()
    d['us']=(d.pays=='US').astype(int); d['left']=(d.bloc=='left').astype(int)
    kw=dict(cov_type='cluster',cov_kwds={'groups':d.locuteur.astype('category').cat.codes}) if cluster else {}
    m=smf.logit(f'{y} ~ us + left',d).fit(disp=0,**kw); ci=m.conf_int()
    r={k:{'OR':float(np.exp(m.params[k])),'lo':float(np.exp(ci.loc[k,0])),'hi':float(np.exp(ci.loc[k,1])),'p':float(m.pvalues[k])} for k in ['us','left']}
    r['N']=int(m.nobs); r['speakers']=int(d.locuteur.nunique()); S[label]=r; return r
A=prep(C,'A'); A['act']=(A.A=='A1').astype(int)
B=prep(C,'B'); B['agency']=(B.B=='B2').astype(int)
fit(A,'act','act_main'); fit(A,'act','act_naive',cluster=False)
fit(A[A.parti!='centre'],'act','act_no_centre'); fit(A[A.role=='parlementaire'],'act','act_mps_only')
fit(B,'agency','agency_main'); fit(B[B.parti!='centre'],'agency','agency_no_centre'); fit(B[B.role=='parlementaire'],'agency','agency_mps_only')
# speaker level
sp=A.dropna(subset=['bloc']).groupby('locuteur').agg(pays=('pays','first'),bloc=('bloc','first'),act=('act','mean')).reset_index()
sp['act_dom']=(sp.act>=.5).astype(int); sp['us']=(sp.pays=='US').astype(int); sp['left']=(sp.bloc=='left').astype(int)
m=smf.logit('act_dom ~ us + left',sp).fit(disp=0)
S['act_speaker_level']={k:{'OR':float(np.exp(m.params[k])),'p':float(m.pvalues[k])} for k in ['us','left']}; S['act_speaker_level']['N']=len(sp)
sb=B.groupby('locuteur').agg(pays=('pays','first'),agency=('agency','max')).reset_index()
t=pd.crosstab(sb.pays,sb.agency); S['agency_speakers']={'FR_share':float(sb[sb.pays=='FR'].agency.mean()),'US_share':float(sb[sb.pays=='US'].agency.mean()),
  'n_FR':int((sb.pays=='FR').sum()),'n_US':int((sb.pays=='US').sum()),'fisher_p':float(fisher_exact(t.values)[1])}
# descriptive
S['A_by_country']=pd.crosstab(A.pays,A.A,normalize='index').round(3).to_dict('index')
S['D_by_country']=pd.crosstab(prep(C,'D').pays,prep(C,'D').D,normalize='index').round(3).to_dict('index')
S['B_gold_by_country']=pd.crosstab(G.pays,G.B,normalize='index').round(3).to_dict('index')
chi=chi2_contingency(pd.crosstab(G.pays,G.B)); S['B_gold_chi2']={'chi2':float(chi[0]),'p':float(chi[1]),'dof':int(chi[2])}
fam=A.groupby(['pays','parti']).act.agg(['mean','size']).reset_index(); S['act_by_family']=fam.round(3).to_dict('records')
json.dump(S,open(f'{OUT}/dh2027_stats.json','w'),indent=1)
# ---- Figure 1: double dissociation
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.edgecolor':'#9a9a9a','axes.linewidth':0.6})
BLUE,ORANGE='#257de0','#f47230'
fig,axs=plt.subplots(1,2,figsize=(6.6,2.1),sharex=True)
for ax,key,title in [(axs[0],'act_main','(a) Calls to act now (dimension A)'),(axs[1],'agency_main','(b) Invokes a public agency (dimension B)')]:
    r=S[key]
    for y,(k,lab,col) in enumerate([('left','Left bloc\n(vs right)',ORANGE),('us','United States\n(vs France)',BLUE)]):
        ax.plot([r[k]['lo'],r[k]['hi']],[y,y],color=col,lw=2); ax.scatter([r[k]['OR']],[y],color=col,s=40,zorder=3,edgecolor='white')
        p=r[k]['p']; ptxt='p < 0.001' if p<.001 else f'p = {p:.2f}'
        ax.text(r[k]['hi']*1.15,y,f"OR {r[k]['OR']:.2f}, {ptxt}",va='center',fontsize=7)
    ax.axvline(1,color='#9a9a9a',lw=0.8,ls='--'); ax.set_xscale('log'); ax.set_xlim(0.25,60)
    ax.set_yticks([0,1]); ax.set_yticklabels(['Left bloc\n(vs right)','United States\n(vs France)']); ax.set_ylim(-.6,1.6)
    ax.set_title(title,fontsize=8,loc='left'); ax.tick_params(length=0)
    for s in ['top','right','left']: ax.spines[s].set_visible(False)
    ax.set_xticks([0.5,1,2,5,10,20]); ax.set_xticklabels(['0.5','1','2','5','10','20'])
    ax.set_xlabel('Odds ratio (log scale), 95% CI clustered by speaker',fontsize=7)
axs[1].set_yticklabels([])
fig.tight_layout()
for e in ('pdf','png'): fig.savefig(f'{OUT}/fig_dissociation.{e}',dpi=300,bbox_inches='tight')
# ---- Figure 2: (a) A1 by family, (b) authority by country (gold)
order=[('FR','gauche_radicale','Rad. left'),('FR','gauche','Left'),('FR','ecologiste','Greens'),('FR','centre','Centre'),('FR','droite','Right'),('FR','droite_radicale','Rad. right'),('US','gauche','Democrats'),('US','droite','Republicans')]
fd={(r['pays'],r['parti']):r for r in S['act_by_family']}
fig,(a1,a2)=plt.subplots(1,2,figsize=(6.6,2.5),gridspec_kw={'width_ratios':[1.3,1]})
vals=[fd[(p,f)]['mean'] for p,f,_ in order]; ns=[fd[(p,f)]['size'] for p,f,_ in order]
cols=[ORANGE if f in LEFT else BLUE for p,f,_ in order]
bars=a1.bar(range(8),vals,color=cols,width=0.65)
for i in (6,7): bars[i].set_hatch('///'); bars[i].set_edgecolor('white')
for i,(v,n) in enumerate(zip(vals,ns)): a1.text(i,v+0.02,f"{v*100:.0f}%",ha='center',fontsize=6.5)
a1.set_xticks(range(8)); a1.set_xticklabels([l for _,_,l in order],rotation=40,ha='right',fontsize=7)
a1.axvline(5.5,color='#9a9a9a',lw=0.6,ls=':'); a1.text(2.5,0.92,'France',ha='center',fontsize=7); a1.text(6.5,0.92,'US',ha='center',fontsize=7)
a1.set_ylim(0,1); a1.set_ylabel('Share "act now" (A1)',fontsize=7); a1.set_title('(a) Disposition to act, by party family',fontsize=8,loc='left')
codes=['B0','B1','B2','B3','B4','B5']; labs=['None','Science','Agency','Industry','Civil soc.','Legal-pol.']
x=np.arange(6); fr=[S['B_gold_by_country']['FR'][c] for c in codes]; us=[S['B_gold_by_country']['US'][c] for c in codes]
a2.bar(x-0.2,fr,0.4,color='#9dc8f7',label='France'); a2.bar(x+0.2,us,0.4,color='#1757ac',label='United States')
a2.set_xticks(x); a2.set_xticklabels(labs,rotation=40,ha='right',fontsize=7); a2.set_ylim(0,0.6)
a2.set_ylabel('Share of interventions',fontsize=7); a2.legend(frameon=False,fontsize=7); a2.set_title('(b) Authority invoked (gold standard)',fontsize=8,loc='left')
for ax in (a1,a2):
    ax.grid(axis='y',color='#eeeeee',lw=0.6); ax.set_axisbelow(True); ax.tick_params(length=0)
    for s in ['top','right']: ax.spines[s].set_visible(False)
fig.tight_layout()
for e in ('pdf','png'): fig.savefig(f'{OUT}/fig_profiles.{e}',dpi=300,bbox_inches='tight')
print(json.dumps({k:v for k,v in S.items() if k.startswith(('act_','agency'))},indent=1))
