// WebGL 2 renderer for Starlemetry's two-layer worlds and baked orbital facilities.
function makeRenderer(canvas) {
  const gl=canvas.getContext('webgl2',{alpha:false,antialias:true,depth:true,powerPreference:'default'});
  if(!gl)throw Error('This display requires WebGL 2. Enable hardware acceleration in your browser.');
  const aniso=gl.getExtension('EXT_texture_filter_anisotropic');
  function program(v,f){
    const p=gl.createProgram();
    for(const [kind,code] of [[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){
      const sh=gl.createShader(kind);
      gl.shaderSource(sh,'#version 300 es\nprecision highp float;\n'+code);
      gl.compileShader(sh);
      if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));
      gl.attachShader(p,sh);
      gl.deleteShader(sh);
    }
    gl.linkProgram(p);
    if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
    const u={};
    for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){
      const {name}=gl.getActiveUniform(p,i);
      u[name]=gl.getUniformLocation(p,name);
    }
    return {p,u};
  }
  const screen=`
  void main() {
    vec2 a=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
    gl_Position=vec4(a*2.-1.,0,1);
  }`;
  const shared=`
  uniform vec2 size,center;
  uniform float radius,dist,air;
  uniform vec3 sun,haze;
  uniform int body;
  float clamp1(float v){return clamp(v,0.,1.);}
  float hash(vec2 p){
    vec3 p3=fract(p.xyx*vec3(.1031,.1030,.0973));
    p3+=dot(p3,p3.yzx+33.33);
    return fract((p3.x+p3.y)*p3.z);
  }
  `;
  const sky=program(screen,shared+`
  uniform vec2 drift;
  uniform float glow;
  uniform float transit;
  uniform float nebula;
  uniform float skyTime;
  out vec4 color;
  float noise(vec2 p){
    vec2 f=fract(p),k=floor(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(k),hash(k+vec2(1,0)),f.x),mix(hash(k+vec2(0,1)),hash(k+vec2(1,1)),f.x),f.y);
  }
  float dust(vec2 p){
    float sum=0.,amp=.5;
    for(int i=0;i<6;i++){
      sum+=noise(p)*amp;
      amp*=.54;
      p=mat2(1.75,1.13,-1.13,1.75)*p+40.;
    }
    return sum;
  }
  vec3 stars(vec2 pos,float cell,float chance,float scale){
    vec2 a=pos/cell,id=floor(a),frac=fract(a);
    float k=hash(id+183.67);
    if(k>chance)return vec3(0);
    float mag=pow(1.-k/chance,7.);
    vec2 xy=(frac-.18-.64*vec2(hash(id+31.),hash(id+5.21)))*cell;
    float r=dot(xy,xy);
    float intensity=(.13+mag)*exp(-r/(.34+scale*mag))+.13*mag*exp(-r/(3.+scale*8.));
    // Stable per-star phase and cadence. Only a minority of bright points vary.
    float seed=hash(id+47.6);
    if(skyTime>0. && seed>.53 && mag>.08){
      float phase=skyTime*(.64+1.74*hash(id+14.4))+seed*53.;
      intensity*=1.+.15*sin(phase)+.045*sin(phase*2.73);
    }
    return intensity*mix(vec3(.54,.76,1),vec3(1.,.92,.79),hash(id+74.));
  }
  void main(){
    vec2 uv=gl_FragCoord.xy/size;
    vec2 px=gl_FragCoord.xy-center*size;
    vec2 q=px/(radius*size.y);
    float r=length(q);
    if(r<.986 && body<20){color=vec4(0.,0.,0.,1.);return;}
    vec2 p=(uv-.5)*vec2(size.x/size.y,1.)+drift;
    float de=dust(p*3.+vec2(17.4,38.1));
    float a=abs(p.y-.42*p.x+.045+.27*(de-.48));
    float fog=dust(p*8.+de*2.);
    float lane=exp(-a*5.8)*smoothstep(.21,.81,fog)*de;
    vec3 col=vec3(.011,.023,.043)+mix(vec3(.03,.069,.109),haze*.16,.45)*de;
    col+=lane*mix(vec3(.12,.13,.22),haze*.36,.5);
    if(nebula>.5){
      float swirl=smoothstep(.22,.79,de+.32*(fog-.5));
      float pillar=smoothstep(.23,.77,noise(p*3.1+fog*.9+de));
      float clouds=(.28+.97*pillar)*swirl*(.39+.78*fog);
      col*=vec3(.59,.58,.61);
      col+=haze*(.031+.43*clouds+.28*lane)*smoothstep(-.71,.31,p.x);
    }
    vec2 st=(gl_FragCoord.xy+size.y*drift)*1080./max(size.y,820.);
    vec3 points=stars(st,12.,.16+lane*.65,.43)+stars(st+45.,39.,.29,1.05)+stars(st-75.,123.,.22,2.3);
    float d=max(r-1.,0.);
    float l=dot(normalize(vec3(q*sqrt(1.-1./(dist*dist)),1./dist)),sun);
    float lit=smoothstep(-.24,.64,l);
    col+=points*(.58+lane);
    float limb=.55*exp(-d*155.)+.2*exp(-d*47.)+.116*exp(-d*12.)+.115*exp(-d*2.75);
    if(body<20){
      col+=haze*(.04+.96*lit)*limb*glow*air;
      col+=vec3(.8,.9,1.)*exp(-d*370.)*lit*.25*air;
    }else col+=haze*.105*exp(-r*r*1.32);
    if(transit>=0.){
      float dir=(atan(q.y,q.x)/6.2831853+.5)*380.;
      float k=hash(vec2(floor(dir),13.));
      float travel=fract(transit*(.25+k*.6)-r*.32+hash(vec2(floor(dir),31.)));
      float trail=exp(-travel*mix(24.,90.,k))*exp(-abs(fract(dir)-.5)*25.);
      col+=mix(vec3(.35,.71,1.),haze,.36)*trail*1.4*smoothstep(.8,2.,r);
    }
    col+=(hash(gl_FragCoord.xy)-.5)*.009;
    color=vec4(col,1.);
  }`);
  const vs=shared+`
  layout(location=0) in vec3 position;
  layout(location=1) in vec3 normal;
  layout(location=2) in vec2 texcoord;
  layout(location=3) in vec4 tangent;
  uniform mat3 rotation;
  uniform float scale;
  out vec3 N,T,P;
  out vec2 uv;
  void main(){
    N=rotation*normal;
    T=rotation*tangent.xyz;
    uv=texcoord;
    P=rotation*position*scale;
    float depth=dist-P.z;
    float f=2.*radius*sqrt(dist*dist-1.);
    // Keep the cloud shell inside the clip volume at the closest flyby.
    gl_Position=vec4(P.xy*f*vec2(size.y/size.x,1.)+(center*2.-1.)*depth,-.45*P.z,depth);
  }`;
  const globe=program(vs,shared+`
  in vec3 N,T,P;
  in vec2 uv;
  uniform sampler2D albedo,relief,weather,cities,roughness;
  uniform float shift,cloudStrength;
  uniform bool hasCities;
  uniform float flatRoughness;
  uniform int layer,terrain,detail;
  out vec4 color;
  vec3 sampleSky(vec3 rgb,vec3 n,float nv,float nl){
    float edge=pow(1.-nv,3.35);
    float air=smoothstep(-.28,.5,nl);
    vec3 skycol=haze*(.11+.89*air);
    rgb=mix(rgb,skycol,edge*.64);
    rgb+=pow(1.-nv,13.)*air*(vec3(.46,.51,.61)+haze*.38);
    rgb+=haze*(.012+.08*air)*(1.-nv);
    rgb+=haze*(.17*exp(-abs(nl+.045)*10.))*(.27+.67*(1.-nv));
    rgb+=vec3(.20,.091,.037)*pow(1.-nv,2.)*exp(-abs(nl)*11.);
    return rgb;
  }
  void main(){
    vec3 n=normalize(N),t=normalize(T),b=normalize(cross(n,t));
    vec3 view=normalize(vec3(0.,0.,dist)-P);
    float nv=clamp1(dot(n,view)),nl=dot(n,sun);
    vec2 dir=vec2(dot(t,sun),-dot(b,sun));
    float day=smoothstep(-.17,.18,nl);
    float twilight=smoothstep(-.18,.035,nl)*(1.-smoothstep(.04,.44,nl));
    vec3 tint=mix(vec3(1.04,1.,.99),vec3(1.18,.72,.51),twilight*.7);
    vec3 rgb;
    float alpha=1.;
    if(layer==0){
      vec3 base=texture(albedo,uv,-.36).rgb;
      vec3 m=texture(relief,uv,-.31).xyz*2.-1.;
      m.xy*=terrain==1?1.33:terrain==2?1.18:1.06;
      vec3 sn=normalize(mat3(t,b,n)*m);
      float diff=max(0.,dot(sn,sun))*.8+max(nl,0.)*.2;
      float direct=day*(.16+diff*1.02);
      if(cloudStrength>0.){
        vec2 tex=uv-vec2(shift,0.);
        vec2 ray=dir*vec2(.001,.002)/max(.15,nl);
        float c=texture(weather,tex+ray).a;
        float c2=texture(weather,tex+ray*1.5,1.1).a;
        float shadow=.41*c+.2*c2;
        if(detail>0){
          float penumbra=textureLod(weather,tex+ray*.78,2.2).a;
          shadow=mix(shadow,.32*c+.13*c2+.21*penumbra,.82);
          if(detail==2)shadow+=.055*texture(weather,tex+ray*2.2,2.).a;
        }
        direct*=1.-cloudStrength*shadow;
      }
      float rough=flatRoughness>=0.?flatRoughness:texture(roughness,uv).r;
      vec3 H=normalize(sun+view);
      float glint=pow(clamp1(dot(sn,H)),mix(85.,18.,rough))*(1.-rough)*day;
      vec3 reflected=base*base*(.004+direct)*tint;
      reflected+=vec3(1.,.91,.76)*glint*(body==2?.13:.48);
      reflected+=vec3(.00062,.0012,.0021);
      rgb=sqrt(max(reflected,vec3(0)));
      if(hasCities){
        vec3 lamps=texture(cities,uv).rgb;
        vec3 halo=textureLod(cities,uv,3.8).rgb;
        float darkness=1.-smoothstep(-.36,.21,nl);
        rgb+=darkness*(lamps*1.18+halo*(terrain==3?.92:.56))*mix(.6,1.,smoothstep(.02,.32,nv));
        if(detail>0 && terrain==3)rgb+=textureLod(cities,uv,5.8).rgb*darkness*vec3(.53,.32,.17);
      }
    }else{
      float density=texture(weather,uv).a;
      float facing=texture(weather,uv+dir*.0015).a;
      float contrast=clamp(density-facing,-.5,.55);
      if(detail>0){
        float shoulder=textureLod(weather,uv+dir*.004,1.5).a;
        contrast+=.58*(density-shoulder);
      }
      float lv=day*(.19+.9*max(nl,0.));
      vec3 base=body==0?vec3(.98,.816,.59):body==1?vec3(1.,.915,.831):vec3(.94,.98,1.);
      rgb=base*sqrt(tint*lv)*(.875+.2*density+.38*contrast)+vec3(.025,.04,.06);
      alpha=clamp1(density*cloudStrength*(1.+.22*(1.-nv)));
    }
    rgb=mix(rgb,sampleSky(rgb,n,nv,nl),air);
    rgb+=(hash(gl_FragCoord.xy)-.5)*.006;
    color=vec4(rgb,alpha);
  }`);
  // Texture units belong to this program and stay fixed between draws.
  gl.useProgram(globe.p);
  ['albedo','relief','weather','cities','roughness'].forEach((name,i)=>gl.uniform1i(globe.u[name],i));
  let shipyard;
  function geometry(doc,binary,mesh){
    const vao=gl.createVertexArray(),buffers=[];
    gl.bindVertexArray(vao);
    function link(index,loc,len){
      const acc=doc.accessors[index], view=doc.bufferViews[acc.bufferView];
      const buf=gl.createBuffer(),target=loc<0?gl.ELEMENT_ARRAY_BUFFER:gl.ARRAY_BUFFER;
      gl.bindBuffer(target,buf);
      gl.bufferData(target,binary.subarray(view.byteOffset,view.byteOffset+view.byteLength),gl.STATIC_DRAW);
      if(loc>=0){
        gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,len,acc.componentType,!!acc.normalized,0,0);
      }
      buffers.push(buf);
    }
    const m=mesh.primitives[0],a=m.attributes;
    link(a.POSITION,0,3);link(a.NORMAL,1,3);
    link(a.TEXCOORD_0,2,2);link(a.TANGENT,3,4);
    link(m.indices,-1,1);
    gl.bindVertexArray(null);
    return {vao,buffers,count:doc.accessors[m.indices].count,type:doc.accessors[m.indices].componentType};
  }
  // Exact JPEG fingerprints of the uniform maps emitted by planets.py at
  // 2048, 3072 and 4096 px. A changed file always falls back to normal decoding.
  const constantMaps={
    Cities:{
      57973:'0b49cc965c9c337a200b4b4d5a250a2405e6ff7607687a340dc70396ea6c46e9',
      129653:'a25ab344f9fb4de875a89ccc4670d2daf8dd51ac2cde0b06111a73fe45935cdc',
      230005:'ee8c8b491edb4aa8f4bbba335abf40b02bc649fdc6231cf639e1a1d7fc31d90b'
    },
    Roughness:{
      24908:'3b22f081c74a2111a68b18c6c53e59d2c9a9596acfd4f50190fe6440050d2007',
      55628:'fd6d50185d108066409ff65e70f2e646869e538a6aa8b83b4cb1ef5834099e43',
      98636:'22c7feea7ab8b9096d43b6a3aaf027011bcccab5eff252f1f9d7525878366165'
    }
  };
  async function uniformMap(name,bytes){
    const expected=constantMaps[name]?.[bytes.length];
    if(!expected||!crypto.subtle)return false;
    const digest=await crypto.subtle.digest('SHA-256',bytes);
    return Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,'0')).join('')===expected;
  }
  async function readModel(data,signal,overviewWidth=0){
    signal?.throwIfAborted();
    const bytes=data instanceof Uint8Array?data:Uint8Array.fromBase64?Uint8Array.fromBase64(data):Uint8Array.from(atob(data),c=>c.charCodeAt(0));
    const len=new DataView(bytes.buffer).getUint32(12,true);
    const doc=JSON.parse(new TextDecoder().decode(bytes.subarray(20,20+len)));
    const bin=bytes.subarray(28+len),images={};
    if(doc.meshes[0].primitives[0].attributes.COLOR_0!==undefined){
      shipyard??=window.createShipyard(canvas,gl);
      return shipyard.read(doc,bin);
    }
    const world={geo:[],images};
    try{
      for(const mesh of doc.meshes)world.geo.push(geometry(doc,bin,mesh));
      for(const entry of doc.images||[]){
        const v=doc.bufferViews[entry.bufferView],name=entry.name;
        const pixels=bin.subarray(v.byteOffset,v.byteOffset+v.byteLength);
        if(await uniformMap(name,pixels)){
          if(name==='Roughness')world.flatRoughness=237/255;
          else world.noCities=true;
          continue;
        }
        signal?.throwIfAborted();
        const source=new Blob([pixels],{type:entry.mimeType});
        const options={premultiplyAlpha:'none',colorSpaceConversion:'none'};
        if(overviewWidth)Object.assign(options,{resizeWidth:overviewWidth,resizeHeight:overviewWidth/2,resizeQuality:'high'});
        const bitmap=await createImageBitmap(source,options);
        try{
          signal?.throwIfAborted();
          const tex=images[name]=gl.createTexture();
          gl.bindTexture(gl.TEXTURE_2D,tex);
          // The generator writes grayscale roughness and alpha-only weather.
          // Keep the original resolution, mip chain and anisotropic filtering.
          const format=name==='Roughness'?gl.RED:name==='Clouds'?gl.ALPHA:gl.RGBA;
          gl.texImage2D(gl.TEXTURE_2D,0,format===gl.RED?gl.R8:format,format,gl.UNSIGNED_BYTE,bitmap);
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
          if(aniso)gl.texParameterf(gl.TEXTURE_2D,aniso.TEXTURE_MAX_ANISOTROPY_EXT,4);
          gl.generateMipmap(gl.TEXTURE_2D);
        }finally{bitmap.close();}
      }
      signal?.throwIfAborted();
      const {Albedo,Relief,Clouds,Cities,Roughness}=images;
      world.textures=[Albedo,Relief,Clouds||Albedo,Cities||Albedo,Roughness||Albedo];
      return world;
    }catch(error){
      dispose(world);
      throw error;
    }
  }
  function dispose(model){
    if(model.mesh){model.dispose();return;}
    Object.values(model.images).forEach(t=>gl.deleteTexture(t));
    model.geo.forEach(m=>{gl.deleteVertexArray(m.vao);m.buffers.forEach(b=>gl.deleteBuffer(b))});
  }
  function rotate(angle,pitch,tilt){
    const c=Math.cos(angle),s=Math.sin(angle),a=Math.cos(pitch),b=Math.sin(pitch),d=Math.cos(tilt),e=Math.sin(tilt);
    return [d*c-e*b*s,e*c+d*b*s,-a*s, -e*a,d*a,b, d*s+e*b*c,e*s-d*b*c,a*c];
  }
  function draw(model,state){
    if(model?.mesh&&state.orbit){
      draw(state.orbit.model,state.orbit.state);
      shipyard.draw(model,state);
      return;
    }
    const {k,haze,angle,pitch,tilt,radius,cx,cy,light,shift,zoom}=state;
    const air=({airless:0,trace:.12,thin:.38})[state.atmosphere]??1;
    // A station's parent, an older cached model and a direct flyby all use this guard.
    const weather=state.atmosphere!=='airless'&&state.atmosphere!=='trace';
    const clouds=weather&&model?.images?.Clouds&&model.geo.length>1 ? state.clouds||0 : 0;
    const W=canvas.width,H=canvas.height;
    const dist=1.23+2.6/Math.max(.6,zoom);
    function use(program){
      gl.useProgram(program.p);
      const u=program.u;
      gl.uniform2f(u.size,W,H);gl.uniform2f(u.center,cx,1-cy);
      gl.uniform1f(u.radius,radius);gl.uniform1f(u.dist,dist);
      gl.uniform1f(u.air,air);
      gl.uniform3f(u.sun,-.91*Math.cos(light),.414,.91*Math.sin(light));
      gl.uniform3fv(u.haze,haze);
      gl.uniform1i(u.body,k);
      return u;
    }
    gl.viewport(0,0,W,H);gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);gl.disable(gl.BLEND);
    if(!state.skipSky){
      const sk=use(sky);
      gl.uniform1f(sk.skyTime,state.time||0);
      gl.uniform2f(sk.drift,Math.sin(angle)*.018,Math.cos(pitch)*.044);
      gl.uniform1f(sk.glow,k===1?1.1:.95);
      gl.uniform1f(sk.transit,state.transit??-1);
      gl.uniform1f(sk.nebula,state.nebula?1:0);
      gl.drawArrays(gl.TRIANGLES,0,3);
    }
    if(!model)return;
    if(k===20){shipyard.draw(model,state);return;}
    const u=use(globe);
    gl.uniform1i(u.terrain,state.terrain||0);
    gl.uniform1i(u.detail,state.detail??1);
    gl.uniform1i(u.hasCities,k!==1&&!model.noCities);
    gl.uniform1f(u.flatRoughness,k===1?1:model.flatRoughness??-1);
    for(let i=0;i<model.textures.length;i++){
      gl.activeTexture(gl.TEXTURE0+i);
      gl.bindTexture(gl.TEXTURE_2D,model.textures[i]);
    }
    gl.uniform1f(u.shift,shift/(2*Math.PI));gl.uniform1f(u.cloudStrength,clouds);
    gl.enable(gl.CULL_FACE);gl.enable(gl.DEPTH_TEST);
    for(let j=0;j<(clouds>0?2:1);j++){
      const part=model.geo[j];
      gl.bindVertexArray(part.vao);
      gl.uniform1i(u.layer,j);
      gl.uniformMatrix3fv(u.rotation,false,rotate(angle+j*shift,pitch,tilt));
      gl.uniform1f(u.scale,j===0?1:1.006);
      if(j){gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);}
      gl.drawElements(gl.TRIANGLES,part.count,gl.UNSIGNED_SHORT,0);
    }
    gl.bindVertexArray(null);
  }
  return {readModel,dispose,draw,gl};
}
