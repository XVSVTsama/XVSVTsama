const SHADES = {0:["#4c4464","#3d3654","#322b47"],1:["#7c5cd6","#6547b8","#4e3494"],
2:["#9d7bea","#8463d6","#6d4fc2"],3:["#c4a6f5","#a985e8","#8f68d8"],4:["#eedcff","#d8bcff","#bd94f5"]};
export default {
  async fetch(request, env, ctx) {
    if (new URL(request.url).pathname === "/stars") {
      const cache = caches.default;
      const cacheKey = new Request(new URL(request.url).origin + "/stars-cache-v2?lang=" + (new URL(request.url).searchParams.get("lang") || "en"));
      const cached = await cache.match(cacheKey);
      if (cached) return cached;
      const repos = "XVSVTsama/XVSVT-Clash-Config,XVSVTsama/Concord-Wiki,XVSVTsama/Concord-Wiki-Demo,XVSVTsama/XVSVT-Clash-Rules,XVSVTsama/XVSVT-Telegram-Plugins,XVSVTsama/XVSVT-Telegram-Private-Relay,XVSVTsama/XVSVTsama";
      let svg = "";
      for (let attempt = 0; attempt < 2 && !svg.includes("<svg"); attempt++) {
        try {
          const upstream = await fetch(`https://api.star-history.com/svg?repos=${repos}&type=Date&theme=dark`,
            {signal: AbortSignal.timeout(8000)});
          if (upstream.ok) svg = await upstream.text();
        } catch {}
      }
      if (!svg.includes("<svg"))
        return new Response('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="200"></svg>',
          {headers: {"Content-Type":"image/svg+xml","Cache-Control":"public, max-age=60"}});
      svg = svg.replace("background:#0d1117","background:transparent;color:#fff");
      svg = svg.replaceAll("fill:#0d1117","fill:transparent");
      const slang = new URL(request.url).searchParams.get("lang") || "en";
      const STAR={en:["Star History","GitHub Stars","Date"],"zh-CN":["星星历史","GitHub 星标","日期"],"zh-TW":["星星歷史","GitHub 星標","日期"],ja:["スター履歴","GitHub スター","日付"],ru:["История звёзд","Звёзды GitHub","Дата"],fa:["تاریخچهٔ ستاره‌ها","ستاره‌های GitHub","تاریخ"],ko:["스타 히스토리","GitHub 스타","날짜"],fr:["Historique des étoiles","Étoiles GitHub","Date"],it:["Storia stelle","Stelle GitHub","Data"]};
      const [st,sa,sd]=STAR[slang]||STAR.en;
      svg = svg.replaceAll("Star History",st).replaceAll("GitHub Stars",sa).replaceAll(">Date<",`>${sd}<`);
      svg = svg.replace("</defs>", `<style>@media (prefers-color-scheme: light){:root{color:#111}text{fill:#111 !important}}path[fill="none"]{stroke-dasharray:3000;stroke-dashoffset:3000;animation:draw 2.5s 0s cubic-bezier(.65,0,.35,1) forwards}@keyframes draw{to{stroke-dashoffset:0}}</style></defs>`);
      const response = new Response(svg, {headers: {"Content-Type":"image/svg+xml",
        "Cache-Control":"public, max-age=3600, s-maxage=43200, stale-while-revalidate=86400"}});
      ctx.waitUntil(cache.put(cacheKey, response.clone()));
      return response;
    }
    const lang = new URL(request.url).searchParams.get("lang") || "en";
    const TITLES={en:["XVSVTsama Contributions","contributions in the last year"],"zh-CN":["XVSVTsama 的贡献","过去一年的贡献"],"zh-TW":["XVSVTsama 的貢獻","過去一年的貢獻"],ja:["XVSVTsama のコントリビューション","過去1年のコントリビューション"],ru:["Вклад XVSVTsama","вкладов за последний год"],fa:["مشارکت‌های XVSVTsama","مشارکت در سال گذشته"],ko:["XVSVTsama 기여","지난 1년간의 기여"],fr:["Contributions de XVSVTsama","contributions l'année dernière"],it:["Contributi di XVSVTsama","contributi nell'ultimo anno"]};
    const [titleText,subText]=TITLES[lang]||TITLES.en;
    const html = await (await fetch("https://github.com/users/XVSVTsama/contributions",
      {headers: {"User-Agent": "Mozilla/5.0"}})).text();
    const cells = new Map();
    for (const m of html.matchAll(/data-date="[\d-]+" id="contribution-day-component-(\d+)-(\d+)" data-level="(\d)"/g))
      cells.set(`${m[1]},${m[2]}`, {row:+m[1], col:+m[2], level:+m[3], count:0});
    for (const m of html.matchAll(/for="contribution-day-component-(\d+)-(\d+)"[^>]*>([^<]*)<\/tool-tip>/g)) {
      const c = cells.get(`${m[1]},${m[2]}`), cm = m[3].match(/(\d+) contribution/);
      if (c && cm) c.count = +cm[1];
    }
    const list = [...cells.values()];
    const total = list.reduce((a,c)=>a+c.count,0);
    const maxCount = Math.max(...list.map(c=>c.count),1);
    const maxCol = Math.max(...list.map(c=>c.col));
    const TW=17, TH=10, W=Math.floor((maxCol+7)*TW/2+60), baseY=92;
    const H=Math.floor(baseY+(maxCol+7)*TH/2+56), ox=30+6*TW/2;
    const ease=t=>{const u=t-1;return 1+2.2*u**3+1.2*u**2;};
    const BASE={1:"#8f6fe0",2:"#b79ced",3:"#d3b8fa",4:"#f5eaff"};
    const shade=(hex,f)=>{const n=parseInt(hex.slice(1),16);
      const c=v=>Math.round(Math.min(255,v*f)).toString(16).padStart(2,"0");
      return "#"+c(n>>16)+c(n>>8&255)+c(n&255);};
    const L=[-0.45,-0.35,0.82], norm=v=>{const m=Math.hypot(...v);return v.map(x=>x/m);};
    const lam=n=>0.28+0.72*Math.max(0,norm(n).reduce((a,v,i)=>a+v*norm(L)[i],0));
    let polys="";
    for (const c of list.sort((a,b)=>(a.row+a.col)-(b.row+b.col)||a.col-b.col)) {
      const x=ox+(c.col-c.row)*TW/2, y=baseY+(c.col+c.row)*TH/2;
      polys+=`<polygon points="${x},${y} ${x+TW/2},${y+TH/2} ${x},${y+TH} ${x-TW/2},${y+TH/2}" fill="${SHADES[0][0]}"/>`;
      if (!c.level) continue;
      const h=6+54*Math.sqrt(c.count/maxCount), base=BASE[c.level];
      const tc=shade(base,lam([0,0,1])), lc=shade(base,lam([-1,0.5,0])), rc=shade(base,lam([0.5,-1,0]));
      const pts=f=>{const hh=2+(h-2)*f;return {
        top:`${x},${(y-hh).toFixed(1)} ${x+TW/2},${(y-hh+TH/2).toFixed(1)} ${x},${(y-hh+TH).toFixed(1)} ${x-TW/2},${(y-hh+TH/2).toFixed(1)}`,
        left:`${x-TW/2},${(y-hh+TH/2).toFixed(1)} ${x},${(y-hh+TH).toFixed(1)} ${x},${y+TH} ${x-TW/2},${y+TH/2}`,
        right:`${x+TW/2},${(y-hh+TH/2).toFixed(1)} ${x},${(y-hh+TH).toFixed(1)} ${x},${y+TH} ${x+TW/2},${y+TH/2}`};};
      const sx=h*0.55, sy=h*0.28;
      polys+=`<polygon points="${x-TW/2+sx},${y+TH/2+sy} ${x+sx},${y+TH+sy} ${x+TW/2+sx},${y+TH/2+sy} ${x+TW/2},${y+TH/2} ${x},${y+TH} ${x-TW/2},${y+TH/2}" fill="#1e1038" opacity="0.30"/>`;
      const begin=(1+c.col*0.03+c.row*0.01).toFixed(2);
      const rise=face=>`<animate attributeName="points" dur="1.2s" begin="${begin}s" fill="freeze" keyTimes="0;0.35;0.7;1" values="${[0,0.35,0.7,1].map(t=>pts(Math.max(ease(t),0.01))[face]).join(";")}"/>`;
      polys+=`<polygon points="${pts(0.01).left}" fill="${lc}" stroke="#3d2878" stroke-width="0.005" stroke-linejoin="round">${rise("left")}</polygon>`
            +`<polygon points="${pts(0.01).right}" fill="${rc}" stroke="#3d2878" stroke-width="0.005" stroke-linejoin="round">${rise("right")}</polygon>`
            +`<polygon points="${pts(0.01).top}" fill="${tc}" stroke="#3d2878" stroke-width="0.005" stroke-linejoin="round">${rise("top")}</polygon>`
;
    }
    const COLORS={Python:"#ffd343",JavaScript:"#f7df1e",HTML:"#e34c26",CSS:"#8b5cf6",Rust:"#dea584",Shell:"#89e051",Kotlin:"#7f52ff",Go:"#00add8",TypeScript:"#3178c6"};
    let LANGS=[];
    try {
      const repos=await (await fetch("https://api.github.com/users/XVSVTsama/repos?per_page=100",{headers:{"User-Agent":"xvsvt-worker"}})).json();
      const totals={};
      await Promise.all(repos.filter(r=>!r.fork).map(async r=>{
        const langs=await (await fetch(r.languages_url,{headers:{"User-Agent":"xvsvt-worker"}})).json();
        for (const [k,v] of Object.entries(langs)) totals[k]=(totals[k]||0)+v;
      }));
      const sorted=Object.entries(totals).sort((a,b)=>b[1]-a[1]).slice(0,6);
      const total=sorted.reduce((a,[,v])=>a+v,0);
      LANGS=sorted.map(([name,v])=>[name,v/total*100,COLORS[name]||"#8b5cf6"]);
    } catch {}
    if (!LANGS.length) LANGS=[["Python",47.16,"#ffd343"]];
    const LT={en:"Language Towers","zh-CN":"语言塔","zh-TW":"語言塔",ja:"言語タワー",ru:"Языковые башни",fa:"برج‌های زبان",ko:"언어 타워",fr:"Tours de langages",it:"Torri dei linguaggi"};
    let towers=`<text x="28" y="${H-190}" fill="#8b5cf6" font-size="15" font-weight="700">${LT[lang]||LT.en}</text>`;
    LANGS.forEach(([name,pct,color],i)=>{
      const cx=58+i*52, h=86*pct/LANGS[0][1], tw=28, th=14, y=H-58;
      const pts=f=>{const hh=Math.max(h*f,0.01);return {
        left:`${cx-tw/2},${y-hh+th/2} ${cx},${y-hh+th} ${cx},${y+th} ${cx-tw/2},${y+th/2}`,
        right:`${cx+tw/2},${y-hh+th/2} ${cx},${y-hh+th} ${cx},${y+th} ${cx+tw/2},${y+th/2}`,
        top:`${cx},${y-hh} ${cx+tw/2},${y-hh+th/2} ${cx},${y-hh+th} ${cx-tw/2},${y-hh+th/2}`};};
      const begin=(1.2+i*0.12).toFixed(2);
      const rise=face=>`<animate attributeName="points" dur="1s" begin="${begin}s" fill="freeze" keyTimes="0;0.6;0.85;1" values="${[0.01,1.08,0.97,1].map(f=>pts(f)[face]).join(";")}"/>`;
      towers+=`<polygon points="${pts(0.01).left}" fill="${color}" opacity="0.55">${rise("left")}</polygon>`
        +`<polygon points="${pts(0.01).right}" fill="${color}" opacity="0.8">${rise("right")}</polygon>`
        +`<polygon points="${pts(0.01).top}" fill="${color}">${rise("top")}</polygon>`
        +`<text x="${cx}" y="${y+th+16}" text-anchor="middle" fill="#9a8fb5" font-size="10">${name}</text>`
        +`<text x="${cx}" y="${y-h-6}" text-anchor="middle" fill="#8b5cf6" font-size="10" font-weight="700">${pct.toFixed(2)}%</text>`;
    });
    const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="'Segoe UI',Ubuntu,sans-serif"><defs><linearGradient id="gl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity="0.5"/><stop offset="1" stop-color="#000000" stop-opacity="0.45"/></linearGradient></defs><text x="28" y="36" fill="#9d7bea" font-size="19" font-weight="700">${titleText}</text><text x="28" y="60" fill="#9a8fb5" font-size="13">${total} ${subText}</text>${polys}${towers}</svg>`;
    return new Response(svg, {headers: {"Content-Type":"image/svg+xml",
      "Cache-Control":"no-cache, no-store, must-revalidate"}});
  }
};
