// Original small-scale instrument models. X is starboard, +Y is up, -Z is forward.
// Plans are drafted in a 100-unit box, then fitted to each variant's proportions.
import * as THREE from 'three';

const paints={
  AEGS:[0x9cabb9,0x485f72,0xd76c49],ANVL:[0xb6c5ca,0x445762,0xf2aa45],ARGO:[0xee7a32,0x385969,0xffcb65],
  CRUS:[0xe6ecf0,0x365671,0x519ecc],DRAK:[0x879395,0x343f4a,0xe89d42],CNOU:[0xd6dce1,0x425268,0xd45e47],
  MISC:[0xc6d0da,0x495a6c,0xe39435],MRAI:[0xd4dce0,0x384466,0xef6446],ORIG:[0xf0f5f9,0x526478,0xdfae66],
  RSI:[0xb2c3d2,0x414e61,0xe88e48],KRIG:[0xbbc4cf,0x34465e,0xf1b36d],VNCL:[0x8796a2,0x292d3c,0xe74737],
  ESPR:[0x78babb,0x315467,0xe2b76f],BANU:[0xcaa467,0x755739,0xb3ffff],GAMA:[0x94bfcc,0x5a4b77,0xec9e4c],
  XNAA:[0x9199c4,0x523558,0xa4f3de],XIAN:[0xabbadc,0x534068,0xfe8636],GLSN:[0xb39d72,0x454d43,0xe88732]
};
const profiles={
  dart:[[-.5,.065,.22],[-.32,.50,.55],[-.09,.83,.96],[.13,1,1],[.39,.79,.81],[.5,.53,.48]],
  knife:[[-.5,.12,.14],[-.35,.34,.4],[-.06,.68,.75],[.26,1,1],[.41,.94,.9],[.5,.7,.55]],
  tube:[[-.5,.55,.54],[-.41,.94,.9],[-.31,1,1],[.34,1,1],[.47,.89,.87],[.5,.78,.76]],
  freighter:[[-.5,.38,.54],[-.39,.68,.76],[-.21,.99,1],[.27,1,1],[.43,.92,.88],[.5,.68,.72]],
  yacht:[[-.5,.07,.2],[-.38,.48,.48],[-.19,.78,.83],[.06,1,1],[.21,.99,.98],[.40,.84,.77],[.5,.47,.43]],
  lens:[[-.5,.09,.05],[-.42,.58,.55],[-.31,.84,.8],[-.13,.98,.98],[.05,1,1],[.29,.87,.7],[.5,.12,.06]],
  armor:[[-.5,.73,.72],[-.43,1,1],[.41,1,1],[.5,.72,.78]],
  can:[[-.5,.92,.92],[-.43,1,1],[.43,1,1],[.5,.91,.91]]
};
const V=THREE.Vector3;
function palette(row){
  const [paint,second,mark]=paints[row.id.split('_')[0]];
  const tag=row.name+' '+row.id;
  const coat=/White|Expedition|Medical|Medic|Triage|Cutlass Red|Avenger|135c|600i|325a|Raven EX|Zeus|Star Runner|Constellation.*Phoenix/.test(tag)?0xe7edf1:
    /Blue|315p|C1 Spirit/.test(tag)?0x79a2bd:/Emerald|Taurus|Shiv|Terrapin|Valkyrie|Harbinger|Freelancer MIS|Gladius$/.test(row.name)?0x869a80:
    /M50|Razor EX|Red|Buccaneer|Omega|M80/.test(tag)?0xd65242:
    /Black|Eclipse|Stealth|Pirate|EXEC|Executive|Raven|Ghost|Carbon|Renegade|Inferno/.test(tag)?0x485564:paint;
  const trim=/Rescue|Medical|Medic|Triage|Red|Pirate|Warlock|Stalker|Assault|Heartseeker|Inferno|Sabre|Gladius|Antares|MIS$/.test(tag)?0xe65442:
    /BIS|Collector|Wikelo|Executive|_Exec|Emerald|_SE|Renegade|Limited|_PIR/.test(tag)?0xfbc460:
    /Blue|CL|Zeus|Titan|DUR|Scout|Ion|Sentinel|Phoenix|C1|Guardian/.test(tag)?0x49bce8:mark;
  return [coat,second,trim];
}
export function shipGeometry(row){
  const {id,hull:k}=row,[skin,slate,paint]=palette(row);
  const dark=0x182531,iron=0x637889,silver=0xd5dfe6,glass=0x14526c,light=0x70e9ff;
  const pos=[],colors=[],lit=[],paletteCache=new Map();
  function vertices(pts,color,glow=0){
    if(!paletteCache.has(color))paletteCache.set(color,new THREE.Color(color).toArray());
    const rgb=paletteCache.get(color);
    for(const p of pts){pos.push(p.x,p.y,p.z);colors.push(...rgb);lit.push(glow);}
  }
  function quad(a,b,c,d,col,glow=0){vertices([a,b,d,b,c,d],col,glow);}
  const sides=fn=>{fn(-1);fn(1);};
  function box(x,y,z,w,h,l,c=skin,yaw=0,g=0){
    const a=Math.sin(yaw),b=Math.cos(yaw);
    const corners=Array.from({length:8},(_,i)=>{
      const u=(i&1?.5:-.5)*w,v=(i&2?.5:-.5)*h,r=(i&4?.5:-.5)*l;
      return new V(x+b*u+a*r,y+v,z+b*r-a*u);
    });
    for(const [i,j,m,n] of [[0,2,3,1],[4,5,7,6],[2,6,7,3],[0,1,5,4],[1,3,7,5],[0,4,6,2]])
      quad(corners[i],corners[j],corners[m],corners[n],c,g);
  }
  // A closed loft with chamfered, round or continuous elliptical sections.
  function shell(x,y,z,w,h,l,profile='freighter',c=skin,round=false,glow=0){
    const shape=round?Array.from({length:20},(_,i)=>[Math.cos(i*Math.PI/10),Math.sin(i*Math.PI/10)]):
      [[1,.36],[.65,.92],[0,1],[-.65,.92],[-1,.36],[-1,-.51],[-.74,-.89],[0,-1],[.74,-.89],[1,-.51]];
    let prev;
    for(const [u,a,b,dy=0] of typeof profile==='string'?profiles[profile]:profile){
      const ring=shape.map(([i,j])=>new V(x+w*.5*a*i,y+h*(.5*b*j+dy),z+l*u));
      if(prev)for(let i=0;i<shape.length;i++){
        const j=(i+1)%shape.length;
        quad(prev[i],prev[j],ring[j],ring[i],c,glow);
      }
      else for(let i=2;i<ring.length;i++)vertices([ring[0],ring[i],ring[i-1]],c,glow);
      prev=ring;
    }
    for(let i=2;i<prev.length;i++)vertices([prev[0],prev[i-1],prev[i]],c,glow);
  }
  // A beam runs between arbitrary 3D attachment points.
  function beam(start,end,diameter,color,glow=0){
    const a=new V(...start),b=new V(...end),direction=b.clone().sub(a).normalize();
    const u=new V(0,Math.abs(direction.y)<.9?1:0,Math.abs(direction.y)<.9?0:1).cross(direction).normalize();
    const v=direction.clone().cross(u);
    const ring=p=>[[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,j])=>p.clone().addScaledVector(u,i*diameter/2).addScaledVector(v,j*diameter/2));
    const front=ring(a),back=ring(b);
    for(let i=0;i<4;i++)quad(front[i],front[(i+1)%4],back[(i+1)%4],back[i],color,glow);
    quad(...back,color,glow);quad(...front.reverse(),color,glow);
  }
  function plate(points,y,h,col,bank=0){
    const sh=new THREE.Shape(points.map(([x,z])=>new THREE.Vector2(x,z)));
    const b=Math.min(.42,h*.19);
    const mesh=new THREE.ExtrudeGeometry(sh,{depth:h-2*b,bevelSegments:1,bevelSize:b,bevelThickness:b});
    const p=mesh.attributes.position,pts=[];
    for(let i=0;i<p.count;i++)pts.push(new V(p.getX(i),y+h*.5-b-p.getZ(i)+Math.abs(p.getX(i))*bank,p.getY(i)));
    vertices(pts,col);mesh.dispose();
  }
  function wing(s,pts,y=0,h=3,bank=0,c=skin){
    const shape=pts.map(([x,z])=>[x*s,z]),mx=shape.reduce((sum,p)=>sum+p[0],0)/shape.length,
      mz=shape.reduce((sum,p)=>sum+p[1],0)/shape.length;
    const inset=(f,g,sx=0,sz=0)=>shape.map(([x,z])=>[mx+f*(x-mx)+s*sx,mz+g*(z-mz)+sz]);
    plate(shape,y,h,slate,bank);
    plate(inset(.968,.935),y+h*.44,.58,c,bank);
    plate(inset(.55,.62,1,1),y+h*.44+.21,.28,slate,bank);
    plate(inset(.50,.41,.5,1.6),y+h*.44+.38,.28,c,bank);
    const inner=inset(.84,.77);
    for(let i=0;i<shape.length;i++){
      const [x,z]=inner[i],[xx,zz]=inner[(i+1)%inner.length];
      if(Math.hypot(xx-x,zz-z)<10)continue;
      const at=t=>[x+(xx-x)*t,y+h*.44+.34, z+(zz-z)*t].map((v,j)=>j===1?v+Math.abs(x+(xx-x)*t)*bank:v);
      beam(at(.08),at(.91),.20,slate);
      if(i===1)beam(at(.09),at(.42),.43,paint);
    }
    const [tx,tz]=shape.reduce((a,b)=>Math.abs(a[0])>Math.abs(b[0])?a:b);
    const mid=[.92*tx+.08*mx,.92*tz+.08*mz];
    box(mid[0],y+h*.5+Math.abs(mid[0])*bank+.12,mid[1],1.45,.92,2.6,paint);
    box(tx,y+Math.abs(tx)*bank,tz,.65,.8,1,s===1?0x7bffd8:0xff735b,0,1.9);
  }
  function wings(...p){sides(s=>wing(s,...p));}
  function vent(x,y,z,w,l,n=7){
    box(x,y,z,w,.55,l,dark);
    for(let j=0;j<n;j++)box(x,y+.31,z+l*((j+.5)/n-.5),.89*w,.21,.36*l/n,iron);
  }
  function barrel(x,y,z,w=1,l=12){
    shell(x,y,z,w,w,l,'can',dark,true);
    shell(x,y,z-l*.44,w*1.3,w*1.3,l*.17,'can',iron,true);
    shell(x,y,z+l*.21,w*1.57,w*1.57,l*.12,'can',silver,true);
    box(x,y,z+l*.38,w*2.4,w*2,l*.46,slate);
  }
  function turret(x,y,z,r=5){
    const base=new THREE.CylinderGeometry(r*.87,r,r*.42,16).toNonIndexed();
    const v=base.attributes.position,pts=[];
    for(let i=0;i<v.count;i++)pts.push(new V(x+v.getX(i),y+v.getY(i),z+v.getZ(i)));
    vertices(pts,dark);base.dispose();
    shell(x,y+r*.23,z,r*1.46,r*.86,r*1.54,'armor',skin);
    sides(s=>barrel(x+s*r*.53,y+r*.46,z-r*.95,r*.18,r*2.6));
    box(x,y+r*.66,z,r*.48,.34,r*.62,slate);
    box(x,y+r*.63,z-r*.41,r*.38,.45,.55,light,0,.7);
  }
  function pod(x,y,z,w,l,c=skin,flat=.9){
    const h=w*flat;
    shell(x,y,z,w*.83,h*.85,l,'can',dark,true);
    shell(x,y,z-l*.085,w,h,l*.69,'tube',c,true);
    for(const [t,d,len,col] of [[-.45,.95,.062,iron],[-.494,.67,.025,dark],[-.508,.37,.013,slate],
      [.27,.93,.075,slate],[.32,.86,.03,iron],[.35,.87,.024,paint],[.4,.92,.07,dark],[.45,.89,.025,iron],[.488,.76,.04,slate]]){
      shell(x,y,z+t*l,w*d,h*d,l*len,'can',col,true);
    }
    shell(x,y,z+.51*l,w*.59,h*.59,l*.028,'can',light,true,1.65);
    shell(x,y,z-.513*l,w*.22,h*.22,l*.016,'can',dark,true);
    for(let i=0;i<12;i++){
      const a=Math.PI*i/6,b=a+.27;
      beam([x+w*.105*Math.cos(a),y+h*.105*Math.sin(a),z-l*.523],
        [x+w*.307*Math.cos(b),y+h*.307*Math.sin(b),z-l*.514],w*.025,iron);
      box(x+w*.401*Math.cos(a),y+h*.401*Math.sin(a),z+l*.417,w*.065,h*.07,l*.15,iron);
    }
    shell(x,y,z-l*.43,w*.98,h*.98,l*.013,'can',slate,true);
    shell(x,y,z-l*.418,w*.98,h*.98,l*.008,'can',silver,true);
    for(const s of [-1,1]){
      box(x+w*.43*s,y,z,w*.15,h*.34,l*.49,slate);
      box(x+w*.42*s,y+h*.2,z-l*.05,w*.1,h*.16,l*.38,iron);
      box(x+w*.46*s,y+h*.21,z+l*.074,w*.06,.26,l*.11,paint);
      for(const p of [-.28,-.23,-.18,-.13])
        box(x+w*.491*s,y+h*.1,z+l*p,.25,h*.17,l*.019,dark);
      beam([x+w*.316*s,y+h*.35,z-l*.28],[x+w*.316*s,y+h*.35,z+l*.22],w*.041,slate);
      box(x+w*.305*s,y+h*.38,z+l*.17,w*.043,.25,l*.048,light,0,1.4);
    }
    vent(x,y+h*.483,z+l*.08,w*.37,l*.195,6);
    box(x,y+h*.491,z-l*.16,w*.5,.42,l*.058,paint);
    box(x,y+h*.46,z+l*.42,w*.35,.42,l*.012,light,0,1.5);
  }
  function pods(x,z,w,l,y=0,c=skin,flat=.9){sides(s=>pod(x*s,y,z,w,l,c,flat));}
  function fin(s,x,y,z,height,len,splay=.4){
    const w=Math.max(.85,height*.13);
    const corners=[[-.5,0],[.04,1],[.36,1],[.50,0]];
    const make=(side)=>corners.map(([t,v])=>new V(s*x+side*w/2+s*splay*height*v,y+v*height,z+len*t));
    const a=make(1),b=make(-1);
    quad(a[0],a[1],a[2],a[3],slate);quad(b[3],b[2],b[1],b[0],slate);
    for(let i=0;i<4;i++){const j=(i+1)%4;quad(a[i],b[i],b[j],a[j],i===1?paint:skin);}
  }
  function fins(x,z,height=13,len=20,splay=.45,y=1){sides(s=>fin(s,x,y,z,height,len,splay));}
  function bridge(x,y,z,w,l,h){
    const shape=[[-.5,.60,.51,-.12],[-.27,.91,.82,0],[.11,1,1],[.49,.93,.79]];
    shell(x,y,z,w*1.07,h*1.18,l,shape,slate);
    shell(x,y,z-l*.04,w,h,l,shape,glass,false,.12);
    // Faceted windscreens with structural ribs, nose lamps and roof trim.
    const glassAt=(s,at)=>[x+s*w*at,y+h*(.5-Math.abs(at)*.16),z+.12*l];
    for(const t of [-.43,-.16,.16,.43]){
      const head=glassAt(Math.sign(t),Math.abs(t));
      const join=[x+t*w*.93,y+h*.38,z-l*.305];
      const bottom=[x+t*w*.61,y-h*.12,z-l*.55];
      beam(head,join,w*.025,iron);beam(join,bottom,w*.025,iron);
    }
    sides(s=>{
      beam([x+s*w*.309,y-h*.08,z-l*.519],[x+s*w*.491,y+h*.02,z-l*.241],w*.06,iron);
      box(x+s*w*.242,y-h*.295,z-l*.53,w*.114,h*.06,l*.044,light,0,1.7);
    });
    box(x,y+h*.585,z+l*.16,w*.47,h*.06,l*.26,skin);
  }
  function cockpit(x,y,z,w,l,h=w*.6){
    if(/^(aurora|cutter|command|clipper|prospector|fortune|raft|mole|moth|mpuv|vulture|srv|asgard|valkyrie|carrack|hercules|freelancer|starlancer|starfarer|starlite|ironclad|caterpillar|idris|tiburon|javelin)$/.test(k)){
      bridge(x,y,z,w,l,h);return;
    }
    shell(x,y,z,w*1.14,h*1.05,l*1.1,'lens',dark,true);
    shell(x,y+.11*h,z,w,h,l,'lens',glass,true,.16);
    for(const u of [-.22,.12]){
      const f=u<0?.926:.99;
      shell(x,y+.115*h,z+u*l,w*f,h*f,l*.033,'can',iron,true);
    }
    box(x,y+h*.61,z-.03*l,.047*w,.32,l*.23,slate);
    sides(s=>{
      const end=[x+s*w*.45,y+h*.32,z-l*.12];
      beam([x+s*w*.22,y+h*.16,z-l*.43],end,w*.031,iron);
      beam(end,[x+s*w*.36,y+h*.21,z+l*.34],w*.034,iron);
    });
    box(x,y+h*.58,z+.13*l,w*.61,.44,.035*l,light,0,.55);
  }
  function hull(w,h,l=92,z=-2,profile='freighter',round=false,x=0){
    shell(x,0,z,w,h,l,profile,skin,round);
    shell(x,-h*.19,z+1,w*.975,h*.84,l*.975,profile,slate,round);
    shell(x,h*.36,z+.1*l,w*.47,h*.41,l*.59,'armor',slate,round);
    sides(s=>{
      box(x+s*w*.445,0,z+l*.07,w*.093,h*.32,l*.40,slate);
      box(x+s*w*.454,h*.105,z+l*.072,w*.10,h*.24,l*.31,iron);
      box(x+s*w*.473,h*.19,z-l*.038,w*.076,h*.15,l*.076,paint);
      box(x+s*w*.32,h*.464,z+l*.1,w*.082,.33,l*.19,paint);
      box(x+s*w*.33,h*.455,z-.021*l,w*.08,.38,l*.019,silver);
      box(x+s*w*.223,h*.18,z+.463*l,w*.29,h*.24,.088*l,dark);
      box(x+s*w*.223,h*.18,z+.506*l,w*.222,h*.144,.01*l,light,0,.9);
    });
    if(l>70){
      sides(s=>{
        const edge=x+s*w*.505;
        box(edge,0,z-.047*l,w*.024,h*.36,l*.212,dark);
        box(edge+s*.09,0,z-.047*l,w*.025,h*.29,l*.193,iron);
        for(let i=0;i<6;i++){
          const p=z+(.006-.025*i)*l;
          box(edge+s*w*.018,-h*.055,p,.54,h*.13,l*.012,slate);
          box(edge+s*w*.03,h*.065,p,.22,h*.037,l*.016,i<2?light:dark,0,i<2?.78:0);
        }
        for(let i=0;i<4;i++)box(x+s*w*.29,h*.48,z+(.182+.027*i)*l,w*.087,.31,l*.013,slate);
      });
    }
    vent(x,h*.567,z+l*.235,w*.28,l*.145,7);
    box(x,h*.57,z,w*.21,.33,l*.145,skin);
  }
  function rack(x,y,z,w,h,l,n,c=skin){
    box(x,y,z,w,h*.8,l,dark);
    for(let i=0;i<n;i++){
      const p=z-l*.5+l*(i+.5)/n;
      shell(x,y,p,w*1.06,h,l*.959/n,'armor',c);
      box(x,y+h*.5,p,w*.62,.55,l*.60/n,slate);
      box(x,y+h*.54,p,w*.55,.44,l*.48/n,iron);
      for(const s of [-1,1])box(x+w*.425*s,y+h*.34,p,w*.106,.8,l*.67/n,paint);
    }
  }
  function boom(x,z,w,l,y=0){
    shell(x,y,z,w,w*.77,l,'armor',slate);
    box(x,y+w*.33,z,w*.64,w*.15,l*.73,skin);
    for(const t of [-.37,-.22,.25,.37])box(x,y+w*.31,z+l*t,w*.91,w*.19,l*.028,paint);
    box(x,y,z-.45*l,w*1.14,w*.93,l*.14,skin);
    box(x,y,z-.532*l,w*.62,w*.57,l*.022,light,0,.76);
  }
  // Fighter wing outlines and stations. Each row defines the port and
  // starboard panels, fuselage, engine spacing, aft fins and canopy.
  const fighters={
    avenger:[[[6,-20],[18,-7],[46,20],[50,26],[48,31],[17,25],[9,34]],26,20,0,20,0,-26],
    gladius:[[[5,-25],[14,-17],[25,0],[49,12],[48,18],[26,19],[18,33],[7,25]],18,15,13,12,18,-21],
    sabre:[[[5,-23],[14,-20],[49,8],[45,22],[21,19],[14,31],[8,15]],23,13,14,12,16,-27],
    raven:[[[7,-23],[18,-19],[48,28],[45,32],[30,17],[21,7],[14,37],[8,20]],21,12,13,12,20,-26],
    vanguard:[[[5,-26],[15,-14],[24,-15],[48,17],[47,24],[20,20],[11,32]],22,17,21,14,25,-27],
    retaliator:[[[6,-30],[20,-15],[26,-9],[50,20],[47,26],[15,15],[10,32]],17,12,13,10,13,-32],
    arrow:[[[6,-18],[17,-9],[48,21],[45,28],[19,18],[8,30]],20,15,10,12,14,-23],
    hornet:[[[8,-17],[18,-19],[48,6],[47,14],[29,15],[25,25],[9,29]],25,19,15,14,23,-24],
    hornet2:[[[9,-14],[22,-17],[48,2],[49,9],[30,17],[19,28],[8,25]],24,16,15,13,21,-25],
    lightning:[[[5,-21],[18,-19],[33,-26],[28,-10],[49,15],[47,23],[33,15],[27,30],[11,19]],21,16,17,14,25,-28],
    gladiator:[[[8,-24],[20,-20],[49,-1],[50,15],[32,17],[22,26],[7,31]],28,18,19,15,20,-26],
    hurricane:[[[5,-22],[17,-10],[42,4],[50,15],[44,22],[22,18],[9,38]],25,20,16,13,16,-25],
    hawk:[[[6,-15],[24,-18],[49,-6],[45,2],[32,3],[21,28],[12,30],[8,21]],24,17,15,13,0,-25],
    mustang:[[[5,-18],[12,-16],[49,15],[49,22],[27,16],[12,38],[6,24]],22,19,15,12,15,-26],
    buccaneer:[[[6,-20],[14,-17],[47,-24],[49,-19],[30,0],[15,14],[6,11]],19,14,24,23,28,-19],
    basher:[[[6,-16],[28,-3],[48,-9],[46,11],[30,23],[10,17]],28,17,24,21,0,-16],
    marauder:[[[7,-19],[27,-18],[49,17],[44,24],[21,16],[8,28]],25,18,19,19,21,-26],
    pitbull:[[[7,-26],[28,-26],[43,-13],[50,17],[39,29],[13,22]],40,32,25,24,30,-19],
    wolf:[[[6,-13],[30,-6],[50,3],[47,10],[32,11],[14,24],[8,21]],26,17,15,13,14,-13],
    stingray:[[[8,-21],[30,-8],[49,6],[46,16],[26,28],[9,40]],31,16,19,14,14,-25],
    merlin:[[[6,-27],[14,-11],[48,18],[45,23],[20,15],[9,31]],22,16,0,15,12,-15],
    archimedes:[[[8,-16],[27,-9],[49,10],[48,16],[23,13],[9,29]],20,15,14,10,12,-16],
    razor:[[[8,-29],[15,-16],[41,7],[48,32],[30,20],[13,24],[8,14]],19,14,22,10,0,-17],
    m50:[[[6,-26],[21,-22],[50,5],[48,14],[25,11],[7,21]],22,16,16,17,15,-19],
    m60:[[[7,-19],[24,-18],[49,2],[49,14],[25,17],[16,31],[8,22]],24,17,18,18,21,-19],
    m80:[[[6,-26],[23,-14],[43,-2],[50,16],[36,19],[18,32],[9,16]],24,18,20,16,18,-18],
    '85x':[[[4,-20],[14,-13],[48,11],[48,18],[27,14],[16,31],[4,24]],26,16,14,11,0,-18],
    '100i':[[[8,-22],[20,-14],[49,12],[49,19],[32,16],[16,34],[9,28]],33,17,16,12,0,-21],
    '300i':[[[8,-30],[19,-13],[44,14],[50,28],[26,19],[12,38],[8,27]],33,19,0,18,12,-21],
    skylark:[[[7,-21],[26,-16],[45,-5],[48,21],[25,13],[10,30]],25,17,18,13,17,-20]
  };
  if(fighters[k]){
    const [points,w,h,ex,ew,fx,cz]=fighters[k],round=/^(ORIG|KRIG|MISC|DRAK_A)/.test(id)||k==='avenger';
    const broad=['buccaneer','basher','pitbull'].includes(k);
    hull(w,h,broad?78:91,-3,round?'yacht':broad?'freighter':'dart',round);
    wings(points,0,3.1,['hawk','mustang','arrow'].includes(k)?.18:k==='vanguard'?-.085:0);
    if(ex)pods(ex,broad?9:21,ew,broad?65:51,1,slate);
    if(!ex||['hornet','hornet2','lightning'].includes(k)||/350r|Omega|Gamma/.test(id))
      pod(0,0,30,ew,41,slate);
    if(fx)fins(fx,29,k==='hornet'?15:11,23,k==='retaliator'?1.1:.6,ew*.31);
    cockpit(0,h*.35,cz,w*.54,/F7CM/.test(id)?36:27,h*.49);
    if(/hornet|gladiator|hurricane/.test(k)){
      if(/F7CR/.test(id))shell(0,h*.6,5,19,5,17,'lens',iron);
      else if(!/F7CS/.test(id))turret(0,h*.57,6,k==='hurricane'?10:7);
    }
    if(['vanguard','retaliator','basher','marauder'].includes(k))turret(0,h*.57,2,4.8);
    if(k==='retaliator')wings([[4,16],[17,15],[31,42],[9,36]],0,2.7);
    if(k==='lightning')wings([[9,-27],[31,-28],[35,-25],[12,-15]],1,2);
    if(k==='hawk')wings([[6,11],[22,-4],[44,36],[41,40],[17,20]],2,3,.38);
    if(k==='buccaneer'||k==='basher')barrel(0,h*.62,-24,2.5,47);
    if(k==='avenger'||k==='gladius'||k==='merlin'||k==='vanguard')barrel(0,-h*.13,-45,1.65,21);
    if(k==='avenger')fin(1,0,7,27,14,24,0);
    if(k==='300i'||k==='100i')wings([[7,4],[37,12],[45,20],[22,17],[9,28]],2,1.7,.13,silver);
    if(k==='wolf')sides(s=>{shell(19*s,0,-18,6,7,51,'knife',slate);barrel(19*s,0,-39,1.2,22);});
    if(k==='razor')wings([[4,22],[35,19],[43,25],[19,31],[6,30]],5,1);
    if(!['100i','razor','merlin','archimedes','wolf'].includes(k))sides(s=>{
      const [x,z]=points.find(a=>a[0]>39);
      const y=(['arrow','mustang','hawk'].includes(k)?.18:k==='vanguard'?-.085:0)*(x-3);
      box(s*(x-3),y-.7,z+1,4.5,2.1,5,slate);
      barrel(s*(x-3),y-1.3,z-2,1.1,13);
    });
  }else switch(k){
    case 'eclipse':
      hull(20,9,78,-10,'knife');cockpit(0,3,-25,9,15,4);
      wings([[1,-49],[49,14],[50,38],[34,23],[29,37],[21,26],[15,43],[8,30],[1,39]],0,4);
      pods(12,9,10,48,0,slate,.45);break;
    case 'ares':
      wings([[3,-33],[19,-24],[48,25],[37,19],[24,34],[2,24]],0,6);
      hull(30,15,89,-5,'knife',false,5);cockpit(6,6,-24,13,26,7);
      pods(20,24,14,49,1,slate,.65);shell(-12,2,-10,13,14,65,'armor',iron);
      if(/Inferno/.test(id))for(let i=0;i<6;i++)barrel(-12+3*Math.cos(i*1.047),2+3*Math.sin(i*1.047),-34,1.8,35);
      else barrel(-12,2,-33,7,39);break;
    case 'intrepid':
      hull(37,16,88,-4,'knife',false,10);cockpit(11,6,-25,16,29,8);
      wing(1,[[7,-36],[46,23],[42,32],[19,19],[9,29]],0,5);
      wing(-1,[[3,-29],[27,-9],[49,26],[45,32],[20,24],[2,34]],0,5);
      pods(23,22,15,48,0,slate,.73);barrel(-13,2,-27,5,39);break;
    case 'mercury':case 'hercules':case 'spirit':{
      const heavy=k==='hercules',runner=k==='mercury';
      hull(heavy?48:runner?53:36,heavy?25:19,97,0,heavy?'freighter':'knife',heavy);
      wings(heavy?[[10,-26],[33,-13],[48,2],[50,20],[37,21],[14,35]]:
        runner?[[8,-32],[29,-21],[38,-5],[49,21],[27,35],[9,29]]:
        [[4,-40],[21,-22],[49,28],[45,32],[25,23],[15,39],[8,39]],0,heavy?7:5);
      pods(heavy?32:23,heavy?10:24,heavy?16:15,heavy?57:46,0,slate,.71);
      cockpit(0,heavy?9:6,heavy?-34:-30,heavy?17:12,19,6);
      if(heavy){
        fins(20,31,14,31,.83,7);wings([[8,18],[36,32],[41,45],[17,40],[7,34]],9,3);
        if(!id.includes('_C2'))turret(0,14,2,5);
        if(id.includes('_A2'))sides(s=>turret(s*20,-10,-19,5));
      }else if(runner){
        turret(0,11,6,6);shell(-28,4,-6,14,8,45,'armor',skin);vent(-28,8,-6,7,12);
        box(-17,5,36,20,8,13,slate);
      }else{
        fins(16,31,9,19,1.2,3);
        if(id.includes('_A1'))turret(0,10,10,4);
      }
      break;
    }
    case 'scorpius':
      hull(20,15,94,-1,'knife');cockpit(0,5,-22,12,32,8);
      sides(s=>{for(const bank of [-1,1]){
        wing(s,[[7,-9],[15,-20],[47,-31],[46,-18],[21,4],[12,21],[7,19]],0,3,bank*.33);
        barrel(44*s,bank*14.5,-32,1.8,20);
        pod(11*s,bank*5,22,9,42,slate);
      }});
      if(!id.includes('Antares'))turret(0,10,8,5);
      else shell(0,9,13,14,7,22,'tube',iron);break;
    case 'mantis':case 'meteor':
      hull(31,17,87,-4,'knife');cockpit(0,6,-25,14,27,9);
      wings([[12,-14],[41,-6],[47,9],[45,34],[20,21],[9,32]],1,3);
      pods(38,12,21,66,0,slate);fins(38,21,11,30,.32,7);
      if(k==='meteor')sides(s=>barrel(s*20,0,-20,4,48));
      else shell(0,10,5,26,6,28,'lens',paint,true);break;
    case 'redeemer':
      hull(36,19,91,-2);cockpit(0,7,-35,15,19,6);
      wings([[10,-13],[35,-4],[40,18],[12,30]],2,6);
      sides(s=>{for(const t of [-1,1])pod(s*36,t*8,11,18,56,skin,.58);});
      turret(0,12,-3,7);turret(0,-11,-22,6);break;
    case 'pisces':
      hull(41,19,98,0,'freighter');wings([[9,-32],[47,3],[49,23],[26,19],[15,29]],0,3);
      cockpit(0,6,-30,25,24,9);pods(24,20,16,47);fins(14,32,10,18,.42,5);break;
    case 'nomad':
      hull(47,17,80,-10,'knife');wings([[8,-38],[32,-18],[49,19],[45,27],[27,20],[20,38],[9,21]],0,7);
      pods(30,18,13,62);cockpit(0,6,-28,19,23,9);rack(0,3,28,43,9,39,2,slate);break;
    case 'cutlass':case 'shiv':{
      const mod=k==='shiv';
      hull(37,23,88,-3,[[ -.5,.31,.37,-.06],[-.39,.51,.62],[-.23,.79,.94],[0,.98,1],[.35,1,.95],[.5,.92,.81]]);
      bridge(0,6,-37,18,24,13);
      shell(0,2,-39,15,12,25,'knife',slate);
      wings([[6,-36],[30,-42],[34,-37],[26,-17],[9,-9]],0,4,-.06);
      wings([[10,-6],[40,8],[45,22],[13,22]],0,6);
      pods(39,25,22,49,1,mod?iron:skin);
      sides(s=>{
        shell(s*16,2,4,7,17,58,'armor',slate);
        box(s*19,0,0,2,13,28,iron);box(s*20,0,-1,1,11,24,dark);
        box(s*20.5,0,-1,1,10,22,skin);
        beam([s*15,8,-21],[s*19,5,9],1.38,iron);
        beam([s*16,6,1],[s*34,1,16],3,slate);
        box(s*17,10,-6,2,1,6,paint);
        fin(s,31,3,35,12,17,.15);
      });
      sides(s=>{barrel(s*28,-2,-38,1.65,17);barrel(s*13,-4,-29,1.45,17);});
      if(mod){pod(-28,4,-7,12,41,slate);barrel(11,12,-27,3,47);}
      turret(0,13,-4,6);break;
    }
    case 'corsair':
      hull(35,21,87,-4,'freighter',false,-6);cockpit(-6,7,-35,15,19,9);
      wing(-1,[[14,-20],[47,-10],[45,11],[24,15],[15,5]],0,5,.13);
      wing(-1,[[13,10],[46,15],[49,29],[20,29]],2,4,-.1);
      wing(1,[[5,-21],[75,-2],[78,15],[47,14],[10,32]],0,5);
      for(const x of [-21,10])pod(x,1,26,15,49,slate);
      sides(s=>pod(-6+s*6,4,28,11,42,iron));
      for(const x of [-16,4])barrel(x,2,-35,2.5,28);
      turret(-6,12,0,5);break;
    case 'cutter':case 'command':case 'clipper':
      hull(k==='command'?36:52,k==='clipper'?39:30,96,0,'freighter');
      cockpit(0,k==='clipper'?14:11,-35,27,18,10);
      wings([[8,-16],[46,-12],[43,16],[10,18]],0,7);
      pods(38,k==='command'?24:5,23,k==='command'?50:56,0,slate);
      if(k==='clipper'){rack(0,20,8,24,9,48,2);fins(20,31,11,24,.34,12);}
      if(id.endsWith('Scout'))shell(0,18,2,20,6,18,'tube',silver,true);break;
    case 'herald':
      hull(43,24,79,-10);pods(22,17,39,65,0,iron);cockpit(0,8,-31,23,24,11);
      sides(s=>{box(43*s,0,-12,4,4,47);barrel(s*42,0,-34,1.8,34);});
      shell(0,15,-8,21,5,18,'lens',silver);break;
    case 'aurora':
      hull(43,29,94,0,'tube');cockpit(0,6,-33,37,35,18);
      sides(s=>{
        for(const t of [-1,1]){
          box(s*31,t*8,-7,27,3,62,slate);
          rack(s*35,t*8,-7,20,4,53,5,iron);
        }
        pod(18*s,0,27,19,43,skin);barrel(26*s,6,-33,2,23);
      });break;
    case 'aurora2':
      hull(28,17,88,-4,'dart');wings([[6,-27],[23,-16],[50,16],[47,21],[16,18],[9,26]],0,4);
      pods(16,20,19,54);cockpit(0,6,-24,17,25,9);fins(16,24,9,23,.88,6);break;
    case 'constellation':case 'centaurus':{
      const big=k==='centaurus',length=id.includes('Taurus')?96:90;
      hull(big?39:33,20,length,-3,'freighter');
      shell(0,1,-30,34,22,30,'freighter',skin);
      bridge(0,2,-41,31,23,19);
      sides(s=>{
        beam([s*10,-6,-48],[s*17,-5,-32],2.1,iron);
        beam([s*10,6,-48],[s*17,6,-32],1.4,skin);
        rack(s*17,5,-5,6,6,22,4,iron);
      });
      wings([[11,-16],[29,-9],[46,10],[41,26],[12,20]],0,6);
      sides(s=>{
        for(const t of [-1,1]){
          pod(s*(34+t*4),t*8,big?20:17,big?17:19,big?58:62,slate,.77);
          shell(s*(34+t*4),t*13,12,18,6,43,'knife',skin);
          barrel(s*(34+t*4),t*8,-17,2,23);
        }
        box(s*23,0,10,18,19,21,iron);
        shell(s*15,9,-19,7,5,25,'knife',iron);
      });
      turret(0,12,-21,5);if(big){turret(0,12,16,6);fins(24,26,12,25,1,8);}
      break;
    }
    case 'zeus':case 'apollo':case 'hermes':case 'galaxy':case 'polaris':case 'perseus':{
      const capital=['polaris','perseus','galaxy'].includes(k);
      const plan={
        zeus:[[7,-41],[31,-11],[50,31],[46,38],[19,30],[9,34]],
        apollo:[[8,-33],[25,-27],[49,11],[45,36],[29,31],[12,37]],
        hermes:[[12,-34],[36,-17],[50,16],[32,27],[21,35],[8,21]],
        galaxy:[[3,-45],[32,-12],[49,27],[49,38],[35,35],[17,24],[7,32]],
        polaris:[[5,-40],[22,-23],[42,11],[50,31],[35,29],[21,35],[7,29]],
        perseus:[[6,-40],[17,-31],[23,-12],[39,3],[46,26],[35,23],[19,33],[9,21]]
      }[k];
      hull(capital?39:44,20,96,0,'knife');wings(plan,0,capital?7:5);
      pods(k==='zeus'?24:30,k==='perseus'?19:25,k==='polaris'?20:16,43,0,slate,.62);
      if(capital)bridge(0,4,-30,8,11,4);
      else cockpit(0,6,-31,17,14,7);
      if(capital){
        shell(0,9,22,23,10,35,'knife',iron);bridge(0,13,17,13,9,4);
        sides(s=>{
          beam([s*7,3,-38],[s*26,4,7],2.8,iron);
          beam([s*7,4,-37],[s*26,5,7],.73,skin);
          shell(s*26,4,13,7,6,25,'knife',iron);
          for(let j=0;j<5;j++)box(s*25,7,10+j*1.5,3,.35,.6,dark);
          for(let j=0;j<4;j++)box(s*(14+j*1.3),6,-3,.72,2,3,iron);
        });
        fins(22,27,11,18,.38,5);pods(10,33,14,32,0,iron,.7);
        for(const a of [13,23,32])sides(s=>turret(s*a,6,(a-22)*1.58,2.55));
        if(k==='perseus'){turret(0,11,-15,8);turret(0,-10,7,9);}
        else rack(0,10,-4,19,3,22,2,skin);
      }else if(k==='apollo'||k==='hermes'){
        sides(s=>rack(s*21,5,3,13,9,40,3,k==='apollo'?silver:iron));
        if(k==='apollo')for(const [w,l] of [[11,4],[4,11]])box(0,11.88,2,w,.54,l,0xe85a51);
      }else {fins(22,27,8,24,.73,6);turret(0,12,8,4);}
      break;
    }
    case 'asgard':case 'valkyrie':case 'paladin':case 'terrapin':{
      const compact=k==='terrapin',gun=k==='paladin';
      hull(compact?64:gun?42:49,compact?31:22,93,-2,compact?'yacht':'freighter');
      wings([[12,-27],[36,-24],[43,-10],[42,25],[16,34]],0,7);
      for(const t of [-1,1])pods(compact?37:38,t*(gun?21:26),compact?22:20,compact?24:32,0,slate,.75);
      cockpit(0,compact?10:7,-31,compact?34:21,25,11);
      if(gun)turret(0,14,0,11);
      else if(compact)shell(0,19,1,22,7,24,'lens',iron);
      else{
        rack(0,11,10,31,4,42,k==='asgard'?2:4);
        turret(0,12,-17,5);
        if(k==='asgard')sides(s=>shell(27*s,4,1,9,10,49,'tube',paint));
      }
      break;
    }
    case 'carrack':
      hull(60,26,99,0,'yacht');wings([[14,-33],[41,-2],[47,19],[34,32],[14,31]],0,7);
      shell(0,0,-32,38,25,35,'freighter',iron,true);cockpit(0,4,-40,31,24,16);
      pods(34,18,20,57);pods(13,30,17,37,0,slate);
      rack(0,14,-2,34,4,21,2);rack(0,-12,2,47,8,39,3);
      sides(s=>{turret(s*35,10,12,5);boom(s*18,-29,4,36,5);});break;
    case 'liberator':
      hull(22,19,95,0,'armor',false,-34);shell(34,0,0,22,19,95,'armor',skin);
      box(0,-2,4,61,11,78,slate);rack(0,4,5,54,4,76,3,iron);
      sides(s=>{pod(s*33,0,34,20,30,slate);turret(s*35,11,-16,5);});
      cockpit(-35,10,-33,16,19,7);break;
    case 'hammerhead':
      wings([[5,-27],[23,-38],[48,-34],[49,-19],[28,-10],[30,24],[42,28],[35,38],[10,35],[18,20],[17,-12]],0,13);
      box(0,0,-28,66,13,18,slate);box(0,0,27,53,13,23,skin);
      shell(0,0,-38,20,12,25,'knife',skin);cockpit(0,4,-42,11,12,6);
      pods(22,31,19,37,0,iron);
      for(const [x,z] of [[38,-27],[27,5],[32,28]])sides(s=>turret(s*x,7,z,6));
      break;
    case 'idris':case 'tiburon':case 'javelin':case 'mauler':{
      const large=k==='javelin'||k==='mauler',w=large?36:k==='idris'?54:41;
      hull(w,21,100,0,k==='mauler'?'knife':'freighter');
      wings(k==='idris'?[[10,-36],[27,-26],[28,-8],[47,12],[38,31],[15,29]]:
        k==='tiburon'?[[8,-34],[34,-39],[36,-31],[23,-13],[42,5],[48,24],[11,34]]:
        [[8,-34],[30,-19],[34,8],[50,13],[47,21],[13,31]],0,8);
      pods(33,19,19,large?55:44);pods(13,32,18,34,0,slate);
      rack(0,11,-10,w*.55,4,45,4);shell(0,12,21,w*.6,14,28,'knife',iron);
      cockpit(0,17,16,14,8,5);
      if(k==='idris')box(0,0,-47,18,8,4,dark);
      if(id.startsWith('AEGS_Idris_M'))barrel(0,-9,-39,4,33);
      for(const n of [-2,-1,0,1,2])sides(s=>turret(s*w*.35,10,n*14,3.2));
      fins(26,24,13,28,.84,5);break;
    }
    case 'ironclad':case 'caterpillar':{
      const wide=k==='ironclad',w=wide?65:39;
      hull(w,22,98,0,'armor',false,-5);rack(-5,8,-8,w*.92,13,76,wide?2:5,iron);
      sides(s=>boom(s*w*.45-5,0,6,86,11));
      pods(wide?24:19,33,wide?23:18,34,0,slate);
      box(w*.5,0,14,32,8,16,iron);
      shell(w*.5+9,3,14,20,15,28,'freighter',skin);cockpit(w*.5+9,8,5,14,11,7);
      if(wide){turret(-18,13,29,5);if(id.includes('Assault'))turret(12,13,29,5);}
      else {turret(-5,14,26,6);box(-25,0,-9,23,6,8);fins(12,33,11,23,1,6);}
      break;
    }
    case 'reclaimer':
      hull(42,26,88,2,'armor');rack(0,12,10,30,9,49,4,slate);
      cockpit(0,11,-29,17,18,9);wings([[10,-31],[38,-29],[43,-10],[32,12],[49,18],[38,29],[11,29]],0,12);
      for(const t of [-1,1])pods(37,22*t,21,37,-1,iron);
      sides(s=>{boom(22*s,-26,10,37,3);turret(24*s,9,17,4);});
      rack(0,19,11,16,4,24,3,iron);
      sides(s=>{boom(7*s,-39,5,32,-12);shell(s*18,10,1,13,10,53,'tube',iron);});
      boom(0,-36,11,34,-12);break;
    case 'mole':case 'moth':case 'raft':case 'srv':case 'mpuv':{
      const small=k==='mpuv',tug=k==='srv';
      hull(tug?40:53,27,small?82:94,-2,'armor');
      wings([[14,-29],[42,-25],[43,22],[19,30]],0,7);
      for(const t of [-1,1])pods(38,t*25,small?23:19,small?28:35,0,slate);
      cockpit(0,10,-34,small?34:26,24,12);
      if(k==='raft'){
        rack(0,-12,3,74,17,54,3,paint);
        sides(s=>boom(27*s,6,7,67,12));
      }else if(k==='moth'){
        sides(s=>{boom(26*s,-17,8,63,13);rack(23*s,-16,5,32,12,52,3);});
      }else if(k==='mole'){
        for(const x of [-31,0,31])turret(x,x===0?-9:8,x===0?-39:-14,8);
        rack(0,14,9,32,7,36,2);
      }else if(tug){boom(0,34,18,33,12);turret(0,16,16,10);}
      else if(id.includes('Transport'))rack(0,12,10,40,9,47,3,silver);
      else if(id.includes('1T'))turret(0,16,10,9);
      else rack(0,-11,10,45,18,48,2,paint);
      break;
    }
    case 'prospector':case 'fortune':case 'vulture':case 'golem':case 'salvation':{
      const long=k==='vulture',misc=['fortune','prospector'].includes(k);
      hull(misc?46:55,26,long?61:81,long?18:7,'freighter',misc);
      cockpit(long?14:0,8,long?-9:-28,27,24,15);
      pods(33,21,23,49,0,slate);
      if(misc){
        for(const t of [-1,1])pods(29,t*19,21,27,-3,skin);
        boom(0,-32,8,36,-4);
        if(k==='fortune')rack(0,15,1,35,7,41,3,paint);
        else shell(0,10,10,22,14,40,'can',iron,true);
      }else{
        sides(s=>boom(s*(long?31:25),long?-15:-20,long?17:13,long?67:51,0));
        if(long)rack(0,12,20,30,5,32,4,iron);
        if(id.includes('_OX'))rack(0,12,6,47,13,56,3,iron);
        if(k==='salvation')pods(40,-15,15,32);
      }
      break;
    }
    case 'freelancer':case 'starlancer':case 'starfarer':case 'starlite':{
      const tank=k==='starfarer'||k==='starlite',broad=k==='starlancer';
      hull(broad?48:40,24,96,0,'freighter',true);cockpit(0,8,-34,29,20,10);
      wings([[12,-22],[47,-3],[50,16],[35,13],[18,29]],0,6);
      pods(34,12,21,broad?63:53,2,skin);
      if(tank){
        for(const x of [-17,0,17])for(const y of [-8,8])pod(x,y,20,16,51,iron);
        boom(0,37,5,36,-13);
      }else if(broad){
        rack(0,11,1,30,7,45,3);turret(0,13,-20,5);
        if(id.includes('TAC'))sides(s=>turret(s*32,13,7,6));
      }else{
        turret(0,12,26,4);
        if(id.endsWith('MAX'))pods(22,16,13,52,-5,slate);
        if(id.endsWith('DUR'))pods(21,2,11,37,7,paint);
      }
      break;
    }
    case 'hulla':case 'hullb':case 'hullc':{
      const n=k==='hullc'?4:k==='hullb'?2:1;
      shell(0,0,-34,45,25,30,'tube',skin,true);cockpit(0,7,-40,30,16,12);
      shell(0,0,7,15,13,74,'can',slate);pods(16,36,27,27,0,skin);
      for(let i=0;i<n;i++){
        const z=-19+43*(i+.5)/n;
        box(0,0,z,79,6,5,iron);
        sides(s=>rack(s*32,0,z,30,21,40/n,2,paint));
        if(n>1)for(const t of [-1,1])rack(0,t*15,z,21,18,40/n,2);
      }
      break;
    }
    case 'reliant':
      hull(22,20,92,-2,'yacht',true);cockpit(0,4,-31,22,33,15);
      wings([[5,-34],[22,-25],[49,-24],[48,28],[32,24],[6,35]],0,6);
      pods(12,21,11,46);pods(46,1,7,64,0,slate);break;
    case '400i':case '600i':case '890jump':{
      const big=k==='890jump';
      hull(big?58:55,20,100,0,big?'knife':'yacht',true);
      wings(big?[[7,-39],[31,-17],[42,4],[50,32],[39,36],[8,39]]:
        k==='600i'?[[3,-37],[35,-18],[49,8],[42,32],[14,38]]:[[10,-20],[35,1],[48,39],[38,32],[11,29]],0,6);
      pods(31,19,16,49,0,slate,.7);
      shell(0,7,6,big?43:41,13,62,'yacht',silver,true);cockpit(0,11,0,big?31:34,36,7);
      if(big){shell(0,13,21,28,10,28,'yacht',skin,true);cockpit(0,16,15,22,12,5);}
      if(k==='400i')shell(0,3,-33,8,6,43,'knife',skin);
      break;
    }
    case 'blade':case 'glaive':case 'scythe':case 'stinger':{
      const wide=k==='stinger';
      hull(wide?37:24,17,81,0,'dart');cockpit(0,6,-21,13,20,10);
      wings([[7,-9],[22,-21],[38,-13],[32,20],[18,38],[9,17]],0,4,-.13);
      pods(15,18,12,44,1,slate);
      sides(s=>{
        const short=k==='blade'||s===1&&k==='scythe';
        wing(s,[[19,-7],[34,-25],[50,short?-21:-48],[40,-1],[30,16],[22,27]],1,3,.17);
        fin(s,12,6,19,13,27,1.1);
        shell(19*s,0,-13,5,5,26,'tube',slate);
        barrel(s*19,1,-22,wide?3:1.5,42);
      });
      if(wide)turret(0,11,3,6);
      break;
    }
    case 'talon':case 'prowler':
      hull(k==='talon'?27:41,k==='talon'?18:26,94,-2,'yacht',true);
      cockpit(0,6,-29,18,24,11);
      sides(s=>{
        for(let i=0;i<4;i++){
          const a=47-i*7,z=i*8;
          wing(s,[[8,-29+z],[a,-9+z],[a-3,20+z],[a-9,9+z],[9,-2+z]],4-i*1.2,3,k==='talon'?-.14:.11,i%2?skin:slate);
        }
        pod(s*18,-1,21,14,41,slate);fin(s,11,0,28,18,32,.8);
      });
      if(k==='prowler')turret(0,14,-9,5);
      break;
    case 'defender':
      hull(35,16,65,13,'yacht',true);pods(16,24,14,42,0,slate);
      wings([[5,-9],[32,-32],[49,-44],[44,-16],[31,14],[9,22]],0,6,.11);
      sides(s=>{shell(s*34,4,-18,16,12,45,'yacht',skin,true);cockpit(s*34,9,-27,10,16,6);
        barrel(s*43,5,-39,2,20);});
      break;
    case 'guardian':case 'fury':case 'khartu':case 'santokyai':{
      const small=k==='fury',upright=k==='santokyai'||k==='khartu';
      shell(0,0,-3,38,33,53,'lens',slate,true);cockpit(0,3,-15,33,38,26);
      sides(s=>{for(const d of [-1,1]){
        const x=upright?32:26,y=d*(upright?25:15);
        wing(s,[[6,-9],[x,-13],[x+7,12],[12,17]],0,5,d*(upright?.74:.53));
        const side=k==='santokyai'?[[x-10,-11],[x+1,-44],[x+9,-17],[x+17,28],[x+1,37],[x-9,15]]:
          k==='khartu'?[[x-8,-9],[x+8,-32],[x+15,-22],[x+9,12],[x+17,35],[x-5,27]]:
          [[x-10,-13],[x+3,small?-31:-48],[x+15,-19],[x+11,34],[x-4,45],[x-10,14]];
        wing(s,side,y,7,d*.12);
        shell(s*(x+3),y+d*6,1,5,4,small?31:48,'knife',slate);
        pod(s*x,y,11,13,46,skin);
        barrel(s*x,y,small?-25:-32,2.5,29);
      }});
      if(k==='guardian'){pods(10,17,15,41,-3,slate);if(id.includes('_QI'))shell(0,7,23,15,9,28,'can',paint,true);}
      if(k==='khartu')wings([[5,-8],[42,-5],[50,19],[12,9]],0,4);
      break;
    }
    case 'syulen':case 'railen':case 'tyilui':case 'hyun':{
      const heavy=['railen','tyilui'].includes(k);
      hull(heavy?38:29,26,83,-6,'dart');cockpit(0,7,-30,18,19,12);
      // Gatac structures are organised around three radial booms.
      for(let j=0;j<3;j++){
        const start=pos.length,angle=j*Math.PI*2/3+Math.PI*.5,a=Math.cos(angle),b=Math.sin(angle);
        wing(1,[[9,-27],[32,-14],[47,22],[30,32],[12,19]],0,10);
        shell(34,0,2,18,19,79,'knife',skin);
        pod(29,0,23,14,48,slate);
        if(heavy){
          rack(44,0,9,14,23,48,k==='railen'?5:3,iron);
          if(k==='tyilui'){pod(41,11,9,10,39);pod(41,-11,9,10,39);}
        }else if(k==='hyun')boom(31,-29,9,39);
        for(let i=start;i<pos.length;i+=3){
          const x=pos[i],y=pos[i+1];pos[i]=x*a-y*b;pos[i+1]=x*b+y*a;
        }
      }
      break;
    }
    default:throw new Error('Missing hull '+k);
  }
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
  geometry.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));
  geometry.setAttribute('luminous',new THREE.Float32BufferAttribute(lit,1));
  geometry.center();
  const extent=geometry.boundingBox.getSize(new V());
  const [length,width,height]=row.size;
  // The matrix lists the folded envelopes on some hulls. Show the deployed span.
  const spread={corsair:65,eclipse:36,scorpius:30,guardian:22,khartu:27,syulen:28,defender:29,blade:21};
  geometry.scale((spread[k]||width)/extent.x,height/extent.y,length/extent.z);
  geometry.computeVertexNormals();geometry.computeBoundingSphere();
  const scale=1/geometry.boundingSphere.radius;
  geometry.scale(scale,scale,scale);
  return geometry;
}
