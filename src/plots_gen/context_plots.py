"""Hardware schematic and unmodified recorded exercise trajectories."""
from .metrics import polyline, scalar_projection
import hashlib
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch, FancyArrowPatch
from matplotlib.ticker import MaxNLocator
import numpy as np

COL={'reference':'#222b33','ideal':'#2375a6','departure':'#c45a32'}

def system(data, writer):
    photo=data.path('MedBand_board_photograph.png')
    copy=photo
    fig=plt.figure(figsize=(9,4.6))
    a=fig.add_axes([.02,.29,.28,.64]);a.imshow(plt.imread(copy));a.axis('off')
    a.set_title('A  MedBand hardware\nSupplied circuit-board photograph',loc='left',fontsize=10)
    b=fig.add_axes([.32,.28,.32,.65]);b.set(xlim=(-1.5,1.5),ylim=(0,2.15));b.axis('off')
    b.set_title('B  Documented mounting\nFront-view schematic',loc='left',fontsize=10)
    # Subject left is on the right of the front-view drawing.
    b.add_patch(Circle((0,1.84),.14,fill=False,edgecolor='#8c969f',lw=2))
    for x,y in [([0,0],[1.7,.85]),([-.4,.4],[1.56,1.56]),
                ([-.4,-.5,-.55],[1.56,1.14,.76]),([.4,.5,.55],[1.56,1.14,.76]),
                ([-.23,.23],[.85,.85]),([-.23,-.31],[.85,.14]),([.23,.31],[.85,.14])]:
        b.plot(x,y,color='#8c969f',lw=3,solid_capstyle='round')
    mounts=[((.535,.85),(.75,.58),'Left wrist'),((.455,1.33),(.72,1.40),'Outer left\nupper arm'),
            ((-.17,1.02),(-1.42,1.17),'Right trunk\nabove hips')]
    for (x,y),(tx,ty),label in mounts:
        b.add_patch(Rectangle((x-.065,y-.045),.13,.09,facecolor='#378575',edgecolor='white',lw=.7,zorder=4))
        b.annotate(label,(x,y),xytext=(tx,ty),ha='left',va='center',fontsize=8,
                   arrowprops=dict(arrowstyle='-',color='#378575',lw=.9))
    b.text(0,.02,'Mounts from reports R2 §7.1.1 / R3 §7.1.1',ha='center',fontsize=7,color='#4c5962')
    c=fig.add_axes([.68,.29,.30,.64]);c.axis('off');c.set(xlim=(-.15,1.15),ylim=(0,1.2))
    c.set_title('C  Orientation-driven model\nFixed topology; schematic',loc='left',fontsize=10)
    c.plot([.05,.05],[.15,.94],lw=5,color='#a2abb2')
    c.plot([.05,.42,.65,.88],[.94,.94,.66,.38],lw=4,color='#a2abb2')
    for xy,label,ty in [((.65,.66),'Elbow-related point',.76),((.88,.38),'Wrist point',.42),((.05,.53),'Trunk-site point',.24)]:
        c.scatter(*xy,s=55,facecolors='white',edgecolors='#c87a24',linewidths=1.8,zorder=3)
        c.annotate(label,xy,xytext=(.30,ty),fontsize=7.5,ha='left',va='center',
                   arrowprops=dict(arrowstyle='-',lw=.7,color='#c87a24'))
    c.text(.31,1.03,'Upper-arm / forearm / trunk attitudes',fontsize=7,ha='center')
    c.text(.52,.02,'Output = first-child position of a bound node\nModel points need not coincide with mounts',
           ha='center',va='bottom',fontsize=7,color='#4c5962')
    p=fig.add_axes([.03,.02,.94,.18]);p.axis('off');p.set(xlim=(0,1),ylim=(0,1))
    labels=['3 wearables\nacc / gyro / mag','BLE + Android\nchannel assembly','Orientation\nestimation','Fixed linked model\nXYZ exports','Reference / query\ncomparison']
    for i,label in enumerate(labels):
        x=.012+i*.2
        p.add_patch(FancyBboxPatch((x,.22),.17,.58,boxstyle='round,pad=.006',
                                  facecolor='#eef3f6',edgecolor='#99a8b4',lw=.8))
        p.text(x+.085,.51,label,ha='center',va='center',fontsize=7.5)
        if i<4:p.add_patch(FancyArrowPatch((x+.173,.51),(x+.197,.51),arrowstyle='-|>',mutation_scale=10,color='#61717b'))
    writer.save(fig,'Figure_1_system')



def prepare_axes(ax, points, title):
    p=np.vstack(points);lo=p.min(0);hi=p.max(0);centre=(lo+hi)/2
    radius=max(float(np.ptp(p,axis=0).max())*.56,1.)
    for setter,value in zip([ax.set_xlim,ax.set_ylim,ax.set_zlim],centre):setter(value-radius,value+radius)
    ax.set_box_aspect((1,1,1));ax.set_proj_type('ortho');ax.view_init(elev=23,azim=-56)
    ax.set(xlabel='X (model mm)',ylabel='Y (model mm)',zlabel='Z (model mm)')
    ax.set_title(title,fontsize=9,pad=2);ax.tick_params(labelsize=6,pad=0)
    for axis in [ax.xaxis,ax.yaxis,ax.zaxis]:
        axis.label.set_size(7);axis.labelpad=0;axis.set_major_locator(MaxNLocator(3))
    return dict(centre_mm=centre.tolist(),axis_half_range_mm=radius,
                view_elevation_deg=23,view_azimuth_deg=-56,projection='orthographic',box_aspect=[1,1,1])


def direction_examples(data, writer):
    manifest=data.read_table('input_manifest.csv');scores=data.read_table('figure_trial_scores.csv')
    lookup={(r['exercise'],r['site'],r['trial']):r for r in manifest}
    arrays={r['source']:data.coordinates(r['source'])[0] for r in manifest}
    # Previously discussed positive and adverse scenarios; first lexicographic
    # prescribed/departure pair displaying the stated reversal at each reference.
    cases=[('A','lowerleftarm','elbow','009','008','1395','Elbow departure / wrist',1),
           ('B','spine','throw','008','012','135','Trunk sway / trunk',-1)]
    fig=plt.figure(figsize=(8.6,7.0));records=[];panels=[]
    for row,(letter,site,condition,refid,pid,did,label,sign) in enumerate(cases):
        ref=lookup['biceps-up',site,refid];r=arrays[ref['source']][:,:3]*1000
        selected=[lookup['biceps-up',site,t] for t in [pid,did]]
        points=[r]+[arrays[x['source']][:,:3]*1000 for x in selected]
        agroup=[x for x in data.read_table('reference_condition_separation.csv') if x['exercise']=='biceps-up'
                and x['site']==site and x['departure']==condition and x['reference_trial']==refid
                and x['variant']=='original' and x['method']=='polyline']
        av={x['direction']:float(x['A']) for x in agroup}
        fig.text(.04,.976-row*.49,f'{letter}  {label}: scenario A {av["q_to_r"]:.3f} → {av["bidirectional"]:.3f}',
                 weight='bold',fontsize=10,va='top')
        values=[]
        for col,(q,colour,role) in enumerate(zip(selected,[COL['ideal'],COL['departure']],['Prescribed','Departure'])):
            a=arrays[q['source']];b=arrays[ref['source']]
            f=float(polyline(a[:,:3],b[:,:3]).mean());rev=float(polyline(b[:,:3],a[:,:3]).mean())
            independently=float(scalar_projection(a[:,:3],b[:,:3]).mean());assert np.isclose(f,independently,atol=1e-13)
            for d,value in [('q_to_r',f),('r_to_q',rev),('bidirectional',(f+rev)/2)]:
                old=next(x for x in scores if x['exercise']=='biceps-up' and x['site']==site
                         and x['trial']==q['trial'] and x['reference_trial']==refid and x['variant']=='original'
                         and x['method']=='polyline' and x['direction']==d)
                assert np.isclose(value,float(old['score_m']),atol=1e-13,rtol=1e-12)
            ax=fig.add_subplot(2,2,row*2+col+1,projection='3d')
            limits=prepare_axes(ax,points,f'{letter}{col+1}  R {refid} + Q {q["trial"]} ({role.lower()})')
            ax.plot(*r.T,color=COL['reference'],lw=1.7,label='Reference '+refid)
            p=a[:,:3]*1000;ax.plot(*p.T,color=colour,lw=1.4,ls='--' if role=='Departure' else '-',label=role+' '+q['trial'])
            ax.scatter(*r[0],s=16,color=COL['reference'],marker='s');ax.scatter(*p[0],s=17,color=colour,marker='o')
            ax.legend(loc='upper right',fontsize=6,frameon=False,bbox_to_anchor=(1.03,1.02))
            ax.text2D(.04,-.18,f'D(Q→R) {f*1000:.2f}   D(R→Q) {rev*1000:.2f}   B {(f+rev)*500:.2f}',
                      transform=ax.transAxes,fontsize=8)
            records.append(dict(panel=letter+str(col+1),exercise='biceps-up',site=site,reference_trial=refid,
                                query_trial=q['trial'],condition=q['condition'],query_source=q['source'],reference_source=ref['source'],
                                query_rows=len(a),reference_rows=len(b),query_xyz_sha256=hashlib.sha256(a[:,:3].tobytes()).hexdigest(),
                                reference_xyz_sha256=hashlib.sha256(b[:,:3].tobytes()).hexdigest(),
                                directed_model_mm=f*1000,reverse_model_mm=rev*1000,bidirectional_model_mm=(f+rev)*500,
                                scenario_A_directed=av['q_to_r'],scenario_A_bidirectional=av['bidirectional']))
            values.append((f,(f+rev)/2));panels.append(dict(panel=letter+str(col+1),**limits))
        assert sign*(values[1][1]-values[0][1])>0 and sign*(values[1][0]-values[0][0])<0
    fig.subplots_adjust(left=.01,right=.98,bottom=.105,top=.93,hspace=.65,wspace=.12)
    fig.text(.5,.008,'Original reconstructed coordinates • no registration or smoothing • distances in model mm',ha='center',fontsize=8)
    writer.save(fig,'Figure_S1_recorded_direction_examples')
    writer.table('trajectory_figure_scores.csv',records)
    writer.json('trajectory_figure_view.json',panels)


def recorded_exercises(data, writer):
    manifest=data.read_table('input_manifest.csv')
    arrays={r['source']:data.coordinates(r['source'])[0] for r in manifest}
    # Deterministic contextual trajectories for all four exercises; not fitted paths.
    fig=plt.figure(figsize=(8.6,6.8));extra=[];exercise_views=[]
    for i,(ex,label) in enumerate([('biceps-up','Biceps curl'),('ohp','Overhead press'),('squat','Squat'),('step-twist','Lunge / turn')]):
        rows=[x for x in manifest if x['exercise']==ex and x['site']=='lowerleftarm']
        ideals=sorted([x for x in rows if x['condition']=='ideal'],key=lambda x:x['trial'])
        departures=sorted([x for x in rows if x['condition'] not in ['ideal','unlabelled']],key=lambda x:(x['condition'],x['trial']))
        selected=[ideals[0],ideals[1],departures[0]]
        pts=[arrays[x['source']][:,:3]*1000 for x in selected]
        ax=fig.add_subplot(2,2,i+1,projection='3d')
        exercise_views.append(dict(panel=i+1,exercise=ex,**prepare_axes(ax,pts,label+' / wrist model site')))
        for j,(x,p) in enumerate(zip(selected,pts)):
            role=['Reference','Prescribed',x['condition']][j]
            ax.plot(*p.T,color=list(COL.values())[j],lw=1.3,label=role+' '+x['trial'])
            extra.append(dict(panel=i+1,exercise=ex,site='lowerleftarm',role=role,trial=x['trial'],source=x['source']))
        ax.legend(fontsize=6.5,frameon=False,loc='upper right')
    fig.subplots_adjust(left=.01,right=.98,bottom=.06,top=.94,hspace=.22,wspace=.12)
    writer.save(fig,'Figure_3_recorded_exercises');writer.table('recorded_exercise_selection.csv',extra)
    writer.json('recorded_exercise_views.json',exercise_views)



def historical(data, writer):
    # Original image retained as pixels. SVG packaging cannot restore vectors
    # or unknown historical fit coefficients, and no numerical refit is invented.
    source = data.path('Stage2_Figure2_original.png')
    fig, ax = plt.subplots(figsize=(6,6))
    ax.imshow(plt.imread(source))
    ax.axis('off')
    fig.subplots_adjust(left=0,right=1,bottom=0,top=1)
    writer.save(fig,'Figure_2_historical_fit')
    if 'png' in writer.formats:
        writer.copy_original(source,'Figure_2_historical_fit.png')
