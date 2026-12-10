"""Fig. 1 (architecture and control flow).

    python paper/scripts/make_flow_figure.py paper/figs
"""
import sys, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Patch
OUT=sys.argv[1]
plt.rcParams.update({"font.family":"serif","font.serif":["DejaVu Serif"],"pdf.fonttype":42})
CLOUD=("#dcebfb","#257de0"); LOCAL=("#d6f3ec","#00a07f"); STORE=("#fdefcc","#c98a00"); NEUT=("#f2f2f2","#777777")
fig,ax=plt.subplots(figsize=(3.45,4.3)); ax.set_xlim(0,10); ax.set_ylim(0,13); ax.axis("off")
def box(x,y,w,h,text,sty,fs=6.6,bold_first=True):
    ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle="round,pad=0.02,rounding_size=0.25",fc=sty[0],ec=sty[1],lw=0.9))
    ax.text(x,y,text,ha="center",va="center",fontsize=fs,color="#1a1a1a",linespacing=1.15)
def arrow(x1,y1,x2,y2,label=None,lx=0,ly=0,conn="arc3"):
    ax.annotate("",xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle="-|>",lw=0.8,color="#333333",mutation_scale=8,connectionstyle=conn,shrinkA=0,shrinkB=0))
    if label: ax.text((x1+x2)/2+lx,(y1+y2)/2+ly,label,fontsize=6.2,color="#333333",ha="center",va="center",fontweight="bold")
L=3.0
box(L,12.4,4.6,0.75,"Question $x$",NEUT)
box(L,11.1,4.6,0.95,"(1) Entity extraction\n(gpt-oss-120b)",CLOUD)
box(L,9.55,5.2,1.35,"(2) Hybrid retrieval\nlexical + graph + semantic → RRF\ntop-$k$ facts, confidence $C$",LOCAL)
# diamond
cx,cy=L,7.6
ax.add_patch(Polygon([(cx,cy+0.95),(cx+2.4,cy),(cx,cy-0.95),(cx-2.4,cy)],closed=True,fc="#ffffff",ec="#333333",lw=0.9))
ax.text(cx,cy,"(3) $C \\geq 0.60$ and\nall facets covered?",ha="center",va="center",fontsize=6.4,linespacing=1.15)
box(L,5.75,4.6,1.05,"(6) Entity isolation\nnumber facts [F1], [F2], …",LOCAL)
box(L,4.2,4.6,1.15,"(7) Local Qwen2.5-3B (NF4)\nanswer citing [F#]\nor fixed refusal",LOCAL)
box(L,2.75,4.6,0.75,"Answer + evidence + sources",NEUT)
R=8.0
box(R,7.6,3.6,1.35,"(4) Web search (Tavily)\nfilter, rank by\nrelevance + authority",CLOUD,fs=6.2)
box(R,5.75,3.6,1.15,"Cloud proposes\ntriples from\ntop-6 sources",CLOUD,fs=6.2)
box(R,4.0,3.6,1.35,"(5) Grounding filter:\nsubject AND object\nin one source",LOCAL,fs=6.2)
box(R,2.15,3.6,1.25,"Store in KG with URL,\nexcerpt, timestamp\n(web_grounded)",STORE,fs=6.2)
arrow(L,12.02,L,11.58); arrow(L,10.62,L,10.23); arrow(L,8.87,L,8.55)
arrow(L,6.8,L,6.28,"yes",lx=0.35); arrow(L,5.22,L,4.78); arrow(L,3.62,L,3.13)
arrow(cx+2.4,cy,R-1.8,7.6,"no",ly=0.22)
arrow(R,6.92,R,6.33); arrow(R,5.17,R,4.68); arrow(R,3.32,R,2.78)
# loop back to retrieval
ax.annotate("",xy=(9.95,2.15),xytext=(R+1.8,2.15),arrowprops=dict(arrowstyle="-",lw=0.8,color="#333333",linestyle=(0,(3,2))))
ax.plot([9.95,9.95],[2.15,9.55],color="#333333",lw=0.8,linestyle=(0,(3,2)))
ax.annotate("",xy=(L+2.6,9.55),xytext=(9.95,9.55),arrowprops=dict(arrowstyle="-|>",lw=0.8,color="#333333",mutation_scale=8,linestyle=(0,(3,2)),shrinkA=0,shrinkB=0))
ax.text(8.0,9.8,"re-retrieve once",fontsize=6,color="#333333",ha="center")
ax.legend(handles=[Patch(fc=CLOUD[0],ec=CLOUD[1],label="cloud"),Patch(fc=LOCAL[0],ec=LOCAL[1],label="local"),Patch(fc=STORE[0],ec=STORE[1],label="persistent store")],
          loc="lower left",bbox_to_anchor=(0.0,-0.01),ncol=3,fontsize=6.2,frameon=False,handlelength=1.2)
fig.subplots_adjust(0,0,1,1)
fig.savefig(f"{OUT}/fig_flow.pdf"); fig.savefig(f"{OUT}/fig_flow.png",dpi=300)
