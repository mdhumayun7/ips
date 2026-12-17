import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams.update({'font.family':'serif','font.serif':['DejaVu Serif'],'mathtext.fontset':'dejavuserif','font.size':7,'pdf.fonttype':42,'svg.fonttype':'none'})
fig,ax=plt.subplots(figsize=(7.16,2.5)); ax.set_xlim(0,120); ax.set_ylim(0,40); ax.axis('off')
def box(x,y,w,h,t,fc='#eef4fc',ec='#257de0'):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.4,rounding_size=1.2',fc=fc,ec=ec,lw=0.9)); ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=6.3,linespacing=1.3)
def arr(x1,y1,x2,y2): ax.annotate('',(x2,y2),(x1,y1),arrowprops=dict(arrowstyle='-|>',lw=0.8,color='#444',mutation_scale=7))
B,O,G='#257de0','#f47230','#00b894'
box(0,15,12,10,'Flow\nfeatures\n$x\\in\\mathbb{R}^{69}$',fc='#f4f4f4',ec='#666')
box(17,26,22,10,'Supervised branch\nXGBoost, score $s_1(x)$\nbenign + known attacks')
box(17,4,22,10,'Density branch\n$k$-means on benign,\n$K=1024$, score $s_2(x)$',fc='#fff1e9',ec=O)
box(45,26,15,10,'Conformal\np-value $p_1$\n(benign $\\mathcal{C}_A$)')
box(45,4,15,10,'Conformal\np-value $p_2$\n(benign $\\mathcal{C}_A$)',fc='#fff1e9',ec=O)
box(68,14,18,12,'Fusion\n$T=\\max_i(-\\log p_i)$\nthresholds on\nbenign $\\mathcal{C}_B$',fc='#e6f8f4',ec=G)
box(95,29,23,8,'BLOCK if $T>\\tau_\\beta$, $s_1>q_\\beta$\nfalse-block $\\leq\\beta$',fc='#fde8e8',ec='#ec4647')
box(95,16,23,8,'ALERT if $T>\\tau_\\alpha$\nfalse-alarm $\\leq\\alpha$',fc='#fff6e0',ec='#d28e05')
box(95,3,23,8,'ALLOW otherwise',fc='#e8f3ea',ec='#008a17')
arr(12,23,17,31); arr(12,17,17,9); arr(39,31,45,31); arr(39,9,45,9); arr(60,31,68,24); arr(60,9,68,16)
arr(86,20,95,33); arr(86,20,95,20); arr(86,20,95,7)
ax.text(77,11,'refresh $\\mathcal{C}_B$ with recent\nverified benign flows\n(drift)',fontsize=6.5,color='#00866c',ha='center',va='top',style='italic')
for e in ('pdf','svg'): fig.savefig(f'figures/fig1_architecture.{e}',bbox_inches='tight')
fig.savefig('figures/fig1_architecture.png',dpi=300,bbox_inches='tight')
