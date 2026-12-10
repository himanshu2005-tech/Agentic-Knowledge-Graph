"""Figs. 4-7 of the paper. Counts are taken from the outputs of
score_benchmark_b.py, analyse_benchmark_a.py and audit_expansion.py.

    python paper/scripts/make_figures.py paper/figs eval/results/accuracy/three_model_50/results.json
"""
import json, sys, matplotlib
import numpy as np
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.lines import Line2D
OUT=sys.argv[1]; R50=sys.argv[2]
plt.rcParams.update({"font.family":"serif","font.serif":["DejaVu Serif"],"font.size":8,"axes.titlesize":8.5,
  "axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#999999","axes.linewidth":0.6,
  "xtick.color":"#444444","ytick.color":"#444444","axes.labelcolor":"#222222","pdf.fonttype":42,
  "xtick.major.width":0.5,"ytick.major.width":0.5,"legend.frameon":False})
BLUE,ORANGE,AQUA,VIOLET="#257de0","#f47230","#00b894","#6a4ce2"; GREY="#9a9a9a"; INK="#222222"; INK2="#555555"
W=3.45  # IEEE column width in inches

def bar_labels(ax,bars,fmt="{:d}",dy=1.5):
    for b in bars:
        h=b.get_height(); ax.text(b.get_x()+b.get_width()/2,h+dy,fmt.format(int(round(h))),ha="center",va="bottom",fontsize=7,color=INK)

# ---------- Fig A: Benchmark B
fig,(a1,a2)=plt.subplots(1,2,figsize=(W,1.9),gridspec_kw={"width_ratios":[1.05,1]})
cfg=["Raw 3B (question only)","Cloud 120B (question only)","3B + evidence","3B + evidence + adapter"]
acc=[11,22,79,79]; cols=[GREY,ORANGE,BLUE,AQUA]
y=np.arange(4)[::-1]
a1.barh(y,acc,color=cols,height=0.62,edgecolor="white",linewidth=1)
for yi,v in zip(y,acc): a1.text(v+2,yi,str(v),va="center",fontsize=7,color=INK)
a1.set_yticks(y); a1.set_yticklabels(["Raw 3B\n(question)","Cloud 120B\n(question)","3B +\nevidence","3B + evid.\n+ adapter"],fontsize=6.5)
a1.set_xlim(0,100); a1.set_xlabel("Correct (of 100)"); a1.set_title("(a) Accuracy",loc="left")
a1.xaxis.grid(True,color="#e6e6e6",linewidth=0.5); a1.set_axisbelow(True); a1.tick_params(axis="y",length=0)
metrics=["Valid\ncite","Strict\ngrounded","Correct\nrefusal*"]
base=[0,2,2/11*100]; ad=[87,79,10/11*100]
x=np.arange(3); w=0.36
b1=a2.bar(x-w/2-0.01,base,w,color=BLUE,edgecolor="white",linewidth=1,label="3B + evidence")
b2=a2.bar(x+w/2+0.01,ad,w,color=AQUA,edgecolor="white",linewidth=1,label="+ adapter")
for bars,vals in ((b1,["0","2","2/11"]),(b2,["87","79","10/11"])):
    for bb,v in zip(bars,vals): a2.text(bb.get_x()+bb.get_width()/2,bb.get_height()+1.5,v,ha="center",va="bottom",fontsize=5.8,color=INK)
a2.set_xticks(x); a2.set_xticklabels(metrics,fontsize=5.9); a2.set_ylim(0,108); a2.set_yticks([0,25,50,75,100]); a2.set_ylabel("% of questions")
a2.set_title("(b) Grounding",loc="left"); a2.yaxis.grid(True,color="#e6e6e6",linewidth=0.5); a2.set_axisbelow(True)
fig.tight_layout(pad=0.3,w_pad=0.6,rect=(0,0.1,1,1))
fig.legend(handles=[Patch(color=BLUE,label="3B + evidence"),Patch(color=AQUA,label="3B + evidence + adapter")],loc="lower right",ncol=2,fontsize=6.2,bbox_to_anchor=(1.0,-0.01),handlelength=1)
fig.text(0.01,0.02,"*of 11 unanswerable",fontsize=5.8,color=INK2)
fig.savefig(f"{OUT}/fig_benchmark_b.pdf"); fig.savefig(f"{OUT}/fig_benchmark_b.png",dpi=300); plt.close(fig)

# ---------- Fig B: confidence gate strip plot
rows=json.load(open(R50))["answers"]; T=lambda v:str(v)=="True"
cats=[("public","Public (30)"),("kg-private","KG-private (8)"),("kg-fact","KG-fact (12)")]
fig,ax=plt.subplots(figsize=(W,1.6))
rng=np.random.default_rng(3)
for yi,(c,lab) in enumerate(cats):
    for r in rows:
        if r["category"]!=c: continue
        conf=float(r["retrieval_confidence"]); hit=T(r["retrieval_contains_expected"]); j=rng.uniform(-0.18,0.18)
        if hit: ax.scatter(conf,yi+j,s=22,color=BLUE,edgecolor="white",linewidth=0.6,zorder=3)
        else: ax.scatter(conf,yi+j,s=24,marker="X",color=ORANGE,edgecolor="white",linewidth=0.5,zorder=3)
ax.axvline(0.60,color=INK,linewidth=0.8,linestyle=(0,(3,2)))
ax.text(0.597,2.55,"τ = 0.60",ha="right",va="center",fontsize=6.8,color=INK)
ax.axvspan(0.44,0.60,color="#f3f3f3",zorder=0); ax.text(0.447,-0.55,"expand route",fontsize=6.3,color=INK2,va="center")
ax.text(0.745,-0.55,"local route",fontsize=6.3,color=INK2,va="center",ha="right")
ax.set_yticks(range(3)); ax.set_yticklabels([l for _,l in cats],fontsize=7); ax.set_ylim(-0.8,2.8); ax.set_xlim(0.44,0.75)
ax.set_xlabel("Retrieval confidence C"); ax.invert_yaxis()
ax.legend(handles=[Line2D([],[],marker="o",linestyle="",color=BLUE,markersize=5,label="answer retrieved"),
                   Line2D([],[],marker="X",linestyle="",color=ORANGE,markersize=5,label="answer not retrieved")],
          loc="lower left",fontsize=6.5,ncol=2,bbox_to_anchor=(0,1.0),handletextpad=0.3,columnspacing=1)
fig.tight_layout(pad=0.3); fig.savefig(f"{OUT}/fig_gate.pdf"); fig.savefig(f"{OUT}/fig_gate.png",dpi=300); plt.close(fig)

# ---------- Fig C: public-question error breakdown
fig,ax=plt.subplots(figsize=(W,1.35))
segs=[("no fact in graph: abstained",5,BLUE),("wrong fact retrieved",2,ORANGE),("wrong fact chosen",2,VIOLET)]
left=0
for lab,n,c in segs:
    ax.barh(1,n,left=left,color=c,edgecolor="white",linewidth=1.5,height=0.6)
    ax.text(left+n/2,1,str(n),ha="center",va="center",color="white",fontsize=7.5,fontweight="bold"); left+=n
ax.barh(0,7,color=AQUA,edgecolor="white",linewidth=1.5,height=0.6); ax.text(3.5,0,"7",ha="center",va="center",color="white",fontsize=7.5,fontweight="bold")
ax.text(7.25,0,"e.g. TypeScript, Lua, F#",va="center",fontsize=6.3,color=INK2)
ax.set_yticks([0,1]); ax.set_yticklabels(["Right only\nwith KG","Right only\nwithout KG"],fontsize=7)
ax.set_xlim(0,12); ax.set_ylim(-0.45,1.45); ax.set_xlabel("Public questions (of 30)")
ax.spines["left"].set_visible(False); ax.tick_params(axis="y",length=0)
fig.tight_layout(pad=0.3,rect=(0,0,1,0.86))
fig.legend(handles=[Patch(color=c,label=l) for l,_,c in segs],loc="upper center",ncol=3,fontsize=5.8,bbox_to_anchor=(0.5,1.0),handlelength=1,columnspacing=0.8)
fig.savefig(f"{OUT}/fig_public_errors.pdf"); fig.savefig(f"{OUT}/fig_public_errors.png",dpi=300); plt.close(fig)

# ---------- Fig D: expansion audit
fig,(b1,b2)=plt.subplots(2,1,figsize=(W,1.75),gridspec_kw={"hspace":1.6})
def stack(ax,parts,title):
    left=0
    for lab,n,c in parts:
        ax.barh(0,n,left=left,color=c,edgecolor="white",linewidth=1.5,height=0.7)
        ax.text(left+n/2,0,f"{n}",ha="center",va="center",fontsize=7,color="white",fontweight="bold"); left+=n
    ax.set_xlim(0,228); ax.set_ylim(-0.45,0.45); ax.set_yticks([]); ax.set_xticks([])
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.set_title(title,loc="left",fontsize=7.3,pad=2)
    ax.legend(handles=[Patch(color=c,label=l) for l,_,c in parts],loc="upper left",bbox_to_anchor=(0,-0.05),ncol=4,fontsize=6,handlelength=0.9,columnspacing=0.7,handletextpad=0.3)
stack(b1,[("traceable to stored excerpt",210,BLUE),("not traceable",18,GREY)],"(a) Grounding re-check of the 228 web-grounded facts")
stack(b2,[("high authority",89,BLUE),("encyclopaedia",29,AQUA),("other low authority",75,ORANGE),("social only",35,VIOLET)],"(b) Best source authority per fact")
fig.subplots_adjust(left=0.02,right=0.98,top=0.9,bottom=0.17)
fig.savefig(f"{OUT}/fig_expansion_audit.pdf"); fig.savefig(f"{OUT}/fig_expansion_audit.png",dpi=300); plt.close(fig)
print("ok")
