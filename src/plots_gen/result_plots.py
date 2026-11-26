"""Result plots retaining the analysis definitions and all adverse cells."""
from collections import defaultdict
import numpy as np
import matplotlib.pyplot as plt

def reference(data, writer):
    scores=data.read_table('figure_trial_scores.csv')
    fig,ax=plt.subplots(figsize=(7,3.6),layout='constrained')
    for variant,label,colour in [('original','Original','#244f76'),('initial_translation','Initial translation','#cc7b20'),('centroid_translation','Centroid translation','#40856a')]:
        refs=defaultdict(list)
        for r in scores:
            if (r['exercise'],r['site'],r['condition'],r['variant'],r['method'],r['direction'])==('ohp','lowerleftarm','ideal',variant,'polyline','q_to_r'):refs[r['reference_trial']].append(float(r['score_m'])*1000)
        ids=sorted(refs);ax.plot(range(len(ids)),[np.median(refs[k]) for k in ids],'o-',label=label,color=colour)
    ax.set_xticks(range(len(ids)),ids,rotation=35,ha='right');ax.set(xlabel='Prescribed reference trial ID',ylabel='Median prescribed-query score (model mm)');ax.legend(frameon=False,fontsize=8);writer.save(fig,'Figure_4_reference')


def methods(data, writer):
    scores=data.read_table('figure_trial_scores.csv')
    sep=data.read_table('reference_condition_separation.csv')
    configs=[('points','q_to_r','Point set →'),('polyline','q_to_r','Polyline →'),('polyline','bidirectional','Polyline ↔'),('spline','q_to_r','Spline →'),('quartic','q_to_r','Quartic →'),('dtw','ordered','DTW'),('time101','paired','Normalised time'),('additive_residual','q_to_r','Additive residual')]
    assert all(sum(r['variant']=='original' and not r['site'].startswith('three') and r['method']==m and r['direction']==d for r in sep)==81 for m,d,_ in configs), 'Expected 81 cells for every configuration'
    fig,(ax,bx)=plt.subplots(1,2,figsize=(8,4),gridspec_kw={'width_ratios':[2.1,1]},layout='constrained')
    vals=[[float(r['A']) for r in sep if r['variant']=='original' and not r['site'].startswith('three') and r['method']==m and r['direction']==d] for m,d,l in configs]
    ax.boxplot(vals,orientation="horizontal",whis=(0,100),tick_labels=[l for m,d,l in configs],patch_artist=True,boxprops={'facecolor':'#c1d6e6'},medianprops={'color':'#173d5c'});ax.set(xlim=(-.03,1.03),xlabel='Empirical A (81 dependent cells per configuration)');ax.invert_yaxis()
    writer.table('Figure_5_methods_A_data.csv',[r for r in sep if r['variant']=='original' and not r['site'].startswith('three') and any(r['method']==m and r['direction']==d for m,d,_ in configs)])
    writer.table('Figure_5_methods_additive_data.csv',[r for r in scores if r['variant']=='original' and not r['site'].startswith('three') and r['method']=='additive_residual'])
    a=[float(r['score_m']) for r in scores if r['variant']=='original' and not r['site'].startswith('three') and r['method']=='additive_residual'];bx.hist(a,bins=np.geomspace(max(min(a),1e-8),max(a),23),color='#a75b43');bx.set(xscale='log',xlabel='Additive score (model m)',ylabel='Query/reference pairs');writer.save(fig,'Figure_5_methods')


def direction(data, writer):
    sep=data.read_table('reference_condition_separation.csv')
    g=sorted({(r['exercise'],r['departure'],r['site']) for r in sep if r['variant']=='original' and r['method']=='polyline' and not r['site'].startswith('three')})
    writer.table('Figure_6_direction_data.csv',[r for r in sep if r['variant']=='original' and r['method']=='polyline' and not r['site'].startswith('three') and r['direction'] in ['q_to_r','r_to_q','bidirectional']])
    labels=[{'biceps-up':'Curl','ohp':'Press','squat':'Squat','step-twist':'Lunge'}[e]+'/'+{'elbow':'elbow','throw':'sway','low-elbows':'low elbows','heels-up':'heels','knees-in':'knees','short':'short','long':'long'}[c]+'/'+{'lowerleftarm':'W','upperleftarm':'E','spine':'T'}[s] for e,c,s in g]
    fig,axes=plt.subplots(1,3,figsize=(7.6,7.2),sharey=True,layout='constrained')
    for ax,d,title in zip(axes,['q_to_r','r_to_q','bidirectional'],['Query → reference','Reference → query','Equal bidirectional mean']):
        arr=np.full((len(g),7),np.nan)
        for i,(e,c,s) in enumerate(g):
            rows=sorted([r for r in sep if (r['exercise'],r['departure'],r['site'],r['variant'],r['method'],r['direction'])==(e,c,s,'original','polyline',d)],key=lambda r:r['reference_trial'])
            for j,r in enumerate(rows):arr[i,j]=float(r['A'])
        cmap=plt.get_cmap('viridis').copy();cmap.set_bad('#dedede');ax.set_facecolor('#dedede');im=ax.pcolormesh(np.ma.masked_invalid(arr),vmin=0,vmax=1,cmap=cmap,rasterized=False);ax.set_ylim(len(g),0)
        ax.set_title(title,fontsize=9);ax.set_xticks(np.arange(7)+.5,range(1,8));ax.set_xlabel('Reference rotation',fontsize=8);ax.set_yticks(np.arange(len(g))+.5,labels,fontsize=9)
    colourbar=fig.colorbar(im,ax=axes,shrink=.55,label='A',pad=.015);colourbar.solids.set_rasterized(False);writer.save(fig,'Figure_6_direction')


def sensitivity(data, writer):
    p=[r for r in data.read_table('perturbation_ranking_summary.csv') if r['method']=='polyline' and r['direction']=='bidirectional']
    assert len(p)==13 and all(int(r['increased'])+int(r['decreased'])+int(r['unchanged'])==81 for r in p), 'Expected 13 complete 81-cell settings'
    writer.table('Figure_7_sensitivity_data.csv',p)
    names={'initial_translation':'Initial translation','centroid_translation':'Centroid translation','decimate2':'Joint stride 2','decimate4':'Joint stride 4','collapse_repeats':'Remove repeated nodes','time_weighted':'Host-time weighting','resample51':'51 time samples','resample101':'101 time samples','reference_half':'Reference stride 2','noise1mm':'Gaussian σ = 1 model mm','noise5mm':'Gaussian σ = 5 model mm','offset10mm':'Query X offset 10 model mm','scale105':'Query expansion 5%'}
    fig,ax=plt.subplots(figsize=(7.8,4.7),layout='constrained');left=np.zeros(len(p))
    for k,label,col in [('increased','A increased','#347d68'),('decreased','A decreased','#be604a'),('unchanged','Unchanged','#d8dce0')]:
        v=np.array([int(r[k]) for r in p]);ax.barh(range(len(p)),v,left=left,label=label,color=col);left+=v
    ax.set_yticks(range(len(p)),[names[r['variant']] for r in p]);ax.invert_yaxis();ax.set(xlabel='Dependent reference/site cells',xlim=(0,81));ax.legend(frameon=False,ncol=3,loc='upper center',bbox_to_anchor=(.5,-.12),fontsize=8);writer.save(fig,'Figure_7_sensitivity')


def external(data, writer):
    rows=[r for r in data.read_table('phytmo_participant_paired_changes.csv') if r['variant']=='original' and r['method']=='polyline' and r['n_arc_points']=='201']
    summaries=data.read_table('phytmo_participant_summary.csv')
    writer.table('Figure_8_external_participant_data.csv',[r for r in rows if r['site']!='four_site_mean'])
    writer.table('Figure_8_external_summary_data.csv',[r for r in summaries if r['variant']=='original' and r['method']=='polyline' and r['n_arc_points']=='201'])
    fig,axes=plt.subplots(1,3,figsize=(9,4.1),sharex=True,layout='constrained')
    for ax,ex in zip(axes,['EFE','EAH','SQT']):
        sites=sorted({r['site'] for r in rows if r['exercise']==ex and r['site']!='four_site_mean'})
        ax.axvline(0,color='#b8bec5',linewidth=1,zorder=0)
        for i,site in enumerate(sites):
            v=sorted([r for r in rows if r['exercise']==ex and r['site']==site],key=lambda r:r['participant'])
            # Stack equal paired values so every participant remains visible.
            byvalue=defaultdict(list)
            for r in v:byvalue[float(r['delta_A'])].append(r)
            for value,people in byvalue.items():
                jitter=np.linspace(-.24,.24,len(people)) if len(people)>1 else [0]
                ax.scatter([value]*len(people),i+np.asarray(jitter),s=12,color='#527c9b',alpha=.75,
                           label='Participant' if i==0 and value==next(iter(byvalue)) else None)
            s=next(r for r in summaries if (r['exercise'],r['site'],r['variant'],r['method'],r['n_arc_points'])==(ex,site,'original','polyline','201'))
            mean,lo,hi=[float(s[k]) for k in ['mean_delta_A','ci_low_mean_delta_A','ci_high_mean_delta_A']]
            ax.errorbar(mean,i+.33,xerr=[[mean-lo],[hi-mean]],fmt='D',markersize=4,color='#b45c20',capsize=3,
                        label='Mean, 95% CI' if i==0 else None)
        ax.set_title(ex);ax.set_yticks(range(len(sites)),[s.replace('_','\n') for s in sites],fontsize=8)
        ax.set(xlim=(-.56,.34),ylim=(-.5,len(sites)-.35),xlabel='Paired ΔA (bidirectional − directed)')
        ax.invert_yaxis();ax.tick_params(axis='x',labelsize=8)
    axes[-1].legend(frameon=False,fontsize=7,loc='upper center',bbox_to_anchor=(.5,-.2))
    writer.save(fig,'Figure_8_external')

