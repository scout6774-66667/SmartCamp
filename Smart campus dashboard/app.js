/* ─── AUTHENTICATION CHECK ─── */
(function checkAuth() {
    const isLoggedIn = sessionStorage.getItem("smartcampus_logged_in");
    
    if (isLoggedIn) {
        // User is logged in, show dashboard
        document.body.classList.add('logged-in');
    } else {
        // User is not logged in, show login overlay
        document.body.classList.remove('logged-in');
    }
    
    // Optional: Check session expiry (24 hours)
    const loginTime = sessionStorage.getItem("smartcampus_login_time");
    if (loginTime) {
        const diff = Date.now() - new Date(loginTime).getTime();
        const hours = diff / (1000 * 60 * 60);
        if (hours > 24) {
            // Session expired
            sessionStorage.clear();
            document.body.classList.remove('logged-in');
        }
    }
})();

/* ─── LOGOUT FUNCTION ─── */
function logout() {
    sessionStorage.clear();
    document.body.classList.remove('logged-in');
    showToast('👋 Logged out successfully', '#12B76A');
}

/* ─── INTEGRATED LOGIN FUNCTIONS ─── */
function toggleLoginPassword() {
    const p = document.getElementById("loginPassword");
    p.type = p.type === "password" ? "text" : "password";
}

function loginUser(e) {
    const btn = document.querySelector(".login-btn");
    const msg = document.getElementById("loginMsg");
    const loading = document.getElementById("loginLoading");
    const loginBtn = document.querySelector(".login-btn");
    
    // Get input values
    let email = document.getElementById("loginEmail").value;
    let pass = document.getElementById("loginPassword").value;
    
    // Show loading
    loginBtn.style.display = "none";
    loading.classList.add("active");
    msg.classList.remove("show");
    
    // Simulate authentication delay
    setTimeout(() => {
        if(email === "admin@smart.com" && pass === "12345"){
            // Store session
            sessionStorage.setItem("smartcampus_logged_in", "true");
            sessionStorage.setItem("smartcampus_user", email);
            sessionStorage.setItem("smartcampus_login_time", new Date().toISOString());
            
            // Show dashboard
            document.body.classList.add('logged-in');
            showToast('✅ Welcome to SmartCampus Dashboard!', '#12B76A');
        } else {
            // Show error
            msg.classList.add("show");
            loginBtn.style.display = "block";
            loading.classList.remove("active");
        }
    }, 1500);
}

// Handle Enter key for login
document.addEventListener('DOMContentLoaded', function() {
    const loginPassword = document.getElementById("loginPassword");
    if (loginPassword) {
        loginPassword.addEventListener("keypress", function(e) {
            if (e.key === "Enter") {
                loginUser({ target: document.querySelector(".login-btn") });
            }
        });
    }
    
    const loginEmail = document.getElementById("loginEmail");
    if (loginEmail) {
        loginEmail.addEventListener("keypress", function(e) {
            if (e.key === "Enter") {
                document.getElementById("loginPassword").focus();
            }
        });
    }
});

/* ─── API CONFIG ─── */
const API_BASE = 'http://localhost:8002';

/* ─── API FUNCTIONS ─── */
async function fetchAPI(endpoint) {
  try {
    const response = await fetch(`${API_BASE}${endpoint}`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return await response.json();
  } catch (error) {
    console.error(`API Error: ${endpoint}`, error);
    return null;
  }
}

async function loadFootfallData() {
  const data = await fetchAPI('/footfall');
  if (data && data.length > 0) {
    const counts = data.slice(0, 14).map(d => d.count || 0);
    const labels = data.slice(0, 14).map((_, i) => {
      const hour = 6 + i;
      return hour < 12 ? `${hour}AM` : hour === 12 ? '12PM' : `${hour-12}PM`;
    });
    return { today: counts, labels };
  }
  return null;
}

async function loadWaterData() {
  const data = await fetchAPI('/water');
  if (data) {
    return {
      day: {
        labels: data.usage_by_hour?.labels || ['6AM','8AM','10AM','12PM','2PM','4PM','6PM','8PM'],
        hostelA: data.usage_by_hour?.hostelA || [800,1200,1800,2200,2100,1900,1600,800],
        hostelC: data.usage_by_hour?.hostelC || [900,1400,2100,3200,3800,3200,2900,1100],
        academic: data.usage_by_hour?.academic || [400,900,1500,1800,1700,1600,1200,500],
        cafeteria: data.usage_by_hour?.cafeteria || [300,600,1800,2400,2200,1900,1400,400]
      },
      week: data.weekly_usage || { labels:['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], total:[82000,87400,79000,91000,88000,65000,48000] },
      month: data.monthly_usage || { labels:['W1','W2','W3','W4'], total:[340000,378000,352000,411000] }
    };
  }
  return null;
}

async function loadWasteData() {
  const data = await fetchAPI('/waste/bins');
  if (data && data.bins) {
    return data.bins.map(b => ({
      id: b.bin_id,
      loc: b.location || 'Unknown',
      fill: b.fill_level,
      overflow: b.status === 'critical' ? 'ASAP' : b.status === 'warning' ? 'Within 2hr' : 'Normal'
    }));
  }
  return null;
}

async function loadOccupancyData() {
  const data = await fetchAPI('/occupancy/rooms');
  if (data && data.rooms) {
    return data.rooms.map(r => ({
      name: r.room_name,
      type: r.room_type,
      cap: r.capacity,
      occ: r.current_occupancy,
      status: r.occupancy_status
    }));
  }
  return null;
}

async function loadMaintenanceData() {
  const data = await fetchAPI('/maintenance/equipment');
  if (data && data.equipment) {
    return data.equipment.map(e => ({
      id: e.id,
      name: e.equipment_name,
      type: '⚙️',
      loc: e.location || 'Unknown',
      health: e.health_score,
      rul: e.rul ? `${e.rul} days` : 'N/A',
      lastCheck: e.last_maintenance || new Date().toISOString().split('T')[0],
      status: e.status
    }));
  }
  return null;
}

async function refreshDataFromAPI() {
  const [footfall, water, waste, occupancy, maintenance] = await Promise.all([
    loadFootfallData(),
    loadWaterData(),
    loadWasteData(),
    loadOccupancyData(),
    loadMaintenanceData()
  ]);
  
  if (footfall) DATA.footfall = footfall;
  if (water) DATA.water = water;
  if (waste) DATA.bins = waste;
  if (occupancy) DATA.rooms = occupancy;
  if (maintenance) DATA.equipment = maintenance;
  
  console.log('Data refreshed from API');
}

/* ─── DATA STORE ─── */
const DATA = {
  footfall: { today:[120,180,350,520,680,730,610,590,847,760,620,450,280,95], labels:['6AM','7AM','8AM','9AM','10AM','11AM','12PM','1PM','2PM','3PM','4PM','5PM','6PM','8PM'] },
  water: {
    day: { labels:['6AM','8AM','10AM','12PM','2PM','4PM','6PM','8PM'], hostelA:[800,1200,1800,2200,2100,1900,1600,800], hostelC:[900,1400,2100,3200,3800,3200,2900,1100], academic:[400,900,1500,1800,1700,1600,1200,500], cafeteria:[300,600,1800,2400,2200,1900,1400,400] },
    week: { labels:['Mon','Tue','Wed','Thu','Fri','Sat','Sun'], total:[82000,87400,79000,91000,88000,65000,48000] },
    month: { labels:['W1','W2','W3','W4'], total:[340000,378000,352000,411000] }
  },
  equipment: [
    { id:1, name:'AC Unit C', type:'❄️', loc:'Block C · Floor 2', health:87, rul:'6 months', lastCheck:'2025-06-01', status:'normal' },
    { id:2, name:'Projector P3', type:'📽️', loc:'Room 301 · CS Dept', health:34, rul:'4–7 days', lastCheck:'2025-06-03', status:'critical' },
    { id:3, name:'Lab Server', type:'🖥️', loc:'CS Server Room', health:61, rul:'3 weeks', lastCheck:'2025-05-30', status:'watch' },
    { id:4, name:'LED Array B2', type:'💡', loc:'Hostel B · Corridor', health:91, rul:'8 months', lastCheck:'2025-06-02', status:'normal' }
  ],
  rooms: [
    { name:'Lab 204', type:'Laboratory', cap:30, occ:11, status:'underused' },
    { name:'Seminar Hall B', type:'Seminar Hall', cap:80, occ:75, status:'occupied' },
    { name:'Room 101', type:'Classroom', cap:40, occ:38, status:'occupied' },
    { name:'Room 203', type:'Classroom', cap:40, occ:0, status:'available' },
    { name:'Library', type:'Library', cap:100, occ:62, status:'occupied' },
    { name:'Lab 105', type:'Laboratory', cap:25, occ:5, status:'underused' }
  ],
  bins: [
    { id:'C1', loc:'Cafeteria', fill:92, overflow:'3:40 PM' },
    { id:'H3', loc:'Hostel Block', fill:78, overflow:'6:00 PM' },
    { id:'A2', loc:'Academic', fill:45, overflow:'Tomorrow AM' },
    { id:'L1', loc:'Library', fill:22, overflow:'—' },
    { id:'C2', loc:'Cafeteria', fill:88, overflow:'4:20 PM' },
    { id:'H1', loc:'Hostel A', fill:61, overflow:'9:00 PM' }
  ],
  notices:[
    { color:'var(--blue)', title:'Model Retrain Tonight', meta:'11:00 PM · YOLOv8 footfall model', tag:'AI', tagClass:'t-bl' },
    { color:'var(--red)', title:'Projector P3 Failure Risk', meta:'Room 301 · Maintenance required', tag:'Urgent', tagClass:'t-rl' },
    { color:'var(--amber)', title:'Cafeteria Bin Overflow', meta:'Pickup required by 5:00 PM', tag:'Waste', tagClass:'t-al' },
    { color:'var(--green)', title:'Weekly Report Ready', meta:'PDF exported · Admin review', tag:'Done', tagClass:'t-gl' }
  ],
  activity:[
    { ico:'🚨', bg:'var(--rl)', text:'Anomaly: Hostel C water spike +25%', time:'5 min ago · Water Module' },
    { ico:'👣', bg:'var(--bl)', text:'Peak footfall at Gate 2 — 847 people/hr', time:'32 min ago · Footfall Module' },
    { ico:'📊', bg:'var(--gl)', text:'Weekly water report exported to PDF', time:'2 hr ago · Reports' },
    { ico:'⚙️', bg:'var(--al)', text:'Projector P3 health score dropped to 34', time:'4 hr ago · Maintenance' },
    { ico:'🏛️', bg:'var(--pl)', text:'Lab 204 flagged as underutilized (35%)', time:'5 hr ago · Occupancy' },
    { ico:'🔔', bg:'var(--gl)', text:'Daily maintenance scan completed', time:'6 hr ago · System' }
  ],
  notifications:[
    { text:'Anomaly: Hostel C water spike +25% detected by Isolation Forest', time:'5 min ago', type:'red', unread:true },
    { text:'Projector P3 heat anomaly — failure predicted in 4–7 days', time:'4 hr ago', type:'amber', unread:true },
    { text:'Cafeteria Bin C1 at 92% — overflow by 3:40 PM', time:'6 hr ago', type:'amber', unread:true },
    { text:'Weekly campus report generated and ready for download', time:'Yesterday', type:'green', unread:false },
    { text:'YOLOv8 footfall model retrain scheduled for tonight 11 PM', time:'Yesterday', type:'blue', unread:false }
  ],
  schedule:[
    { time:'09:00', color:'var(--blue)', title:'Footfall Analysis', sub:'YOLOv8 + DeepSORT run', chip:'Running', chipStyle:'background:var(--bl);color:#1D4ED8' },
    { time:'12:00', color:'var(--green)', title:'Water Anomaly Check', sub:'Isolation Forest scan', chip:'Done', chipStyle:'background:var(--gl);color:#027A48' },
    { time:'15:00', color:'var(--amber)', title:'Waste Bin Prediction', sub:'Regression model update', chip:'Pending', chipStyle:'background:var(--al);color:#B54708' },
    { time:'18:00', color:'var(--purple)', title:'Daily Report Export', sub:'PDF + Excel generation', chip:'Scheduled', chipStyle:'background:var(--pl);color:#6D28D9' }
  ],
  logLines:[],
  zones:['Gate 1','Gate 2','Cafeteria','Library','Parking','Hostel A']
};

/* ─── CHARTS ─── */
let charts = {};

function makeChart(id, type, labels, datasets, opts={}) {
  const ctx = document.getElementById(id);
  if (!ctx) return;
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(ctx, {
    type,
    data: { labels, datasets },
    options: {
      responsive:true, maintainAspectRatio:true,
      plugins: {
        legend:{ display:opts.legend||false, labels:{font:{family:'Plus Jakarta Sans',size:12},boxWidth:10,padding:14} },
        tooltip:{ titleFont:{family:'Plus Jakarta Sans',weight:'700'}, bodyFont:{family:'Plus Jakarta Sans'} }
      },
      scales: opts.noScales ? {} : {
        x:{ grid:{color:'#F0F2F5',drawBorder:false}, ticks:{font:{family:'JetBrains Mono',size:10},color:'#98A2B3'} },
        y:{ grid:{color:'#F0F2F5',drawBorder:false}, ticks:{font:{family:'JetBrains Mono',size:10},color:'#98A2B3'}, beginAtZero:true, ...opts.yAxis }
      },
      ...opts.extra
    }
  });
}

function initCharts() {
  makeChart('footfallChart','bar',DATA.footfall.labels,
    [{data:DATA.footfall.today,backgroundColor:DATA.footfall.today.map(v=>v===847?'#1D4ED8':'#60A5FA'),borderRadius:5,borderSkipped:false}]);

  makeChart('footfallChartFull','bar',DATA.footfall.labels,
    [{label:'People Count',data:DATA.footfall.today,backgroundColor:'#60A5FA',borderRadius:5,borderSkipped:false}],{legend:true});

  makeChart('gateChart','bar',DATA.zones,
    [{label:'Entries',data:[312,412,280,190,340,167],backgroundColor:'#3B82F6',borderRadius:4,borderSkipped:false},
     {label:'Exits',data:[290,400,260,175,310,155],backgroundColor:'#A5B4FC',borderRadius:4,borderSkipped:false}],{legend:true});

  makeChart('predictionChart','line',['10AM','11AM','12PM','1PM','2PM','3PM'],
    [{label:'Actual',data:[680,730,610,590,847,760],borderColor:'#3B82F6',backgroundColor:'rgba(59,130,246,.1)',tension:.4,fill:true,pointRadius:3},
     {label:'Predicted',data:[null,null,null,null,null,760,820,750,680],borderColor:'#A78BFA',borderDash:[5,4],tension:.4,pointRadius:2}],{legend:true});

  makeChart('wasteChart','bar',['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],
    [{label:'Cafeteria',data:[42,48,44,51,47,30,18],backgroundColor:'#F04438',borderRadius:4,borderSkipped:false},
     {label:'Hostel',data:[28,31,29,33,30,22,14],backgroundColor:'#F79009',borderRadius:4,borderSkipped:false},
     {label:'Academic',data:[18,22,19,24,21,8,4],backgroundColor:'#12B76A',borderRadius:4,borderSkipped:false}],{legend:true});

  renderWaterChart('day');

  makeChart('occupancyChart','bar',['8AM','9AM','10AM','11AM','12PM','1PM','2PM','3PM','4PM','5PM'],
    [{label:'Rooms Occupied',data:[20,45,72,88,91,94,97,85,70,55],
      backgroundColor:(ctx)=>{const v=ctx.dataset.data[ctx.dataIndex];return v>90?'#7F56D9':v>70?'#A78BFA':'#C4B5FD'},borderRadius:5,borderSkipped:false}],
    {legend:false,yAxis:{max:150}});

  makeChart('utilizationChart','line',['8AM','10AM','12PM','2PM','4PM','6PM'],
    [{label:'Utilization %',data:[28,60,72,78,65,45],borderColor:'#12B76A',backgroundColor:'rgba(18,183,106,.1)',tension:.4,fill:true,pointBackgroundColor:'#12B76A',pointRadius:4}],{legend:false});

  makeChart('healthChart','bar',DATA.equipment.map(e=>e.name),
    [{data:DATA.equipment.map(e=>e.health),backgroundColor:DATA.equipment.map(e=>e.health>=80?'#12B76A':e.health>=50?'#F79009':'#F04438'),borderRadius:5,borderSkipped:false}],{yAxis:{max:100}});

  makeChart('tempChart','line',['9AM','10AM','11AM','12PM','1PM','2PM','3PM','4PM'],
    [{label:'Projector P3 Temp (°C)',data:[38,41,44,48,55,62,68,72],borderColor:'#F04438',backgroundColor:'rgba(240,68,56,.1)',tension:.4,fill:true,pointRadius:3},
     {label:'Normal Range',data:[40,40,40,40,40,40,40,40],borderColor:'#12B76A',borderDash:[6,4],tension:0,pointRadius:0}],{legend:true});

  makeChart('throughputChart','line',['0','5','10','15','20','25','30'],
    [{label:'Frames/s',data:[24,25,23,24,26,25,24],borderColor:'#3B82F6',backgroundColor:'rgba(59,130,246,.1)',tension:.4,fill:true},
     {label:'API calls/min',data:[60,65,58,72,68,63,67],borderColor:'#12B76A',backgroundColor:'rgba(18,183,106,.1)',tension:.4,fill:true}],{legend:true});

  makeChart('donutChart','doughnut',['Occupied','Partial','Available'],
    [{data:[62,18,20],backgroundColor:['#7F56D9','#12B76A','#E4E7EC'],borderWidth:0,hoverOffset:4}],
    {noScales:true,legend:false,extra:{cutout:'70%'}});
}

/* ─── CHART PERIOD SWITCHERS ─── */
function setChartPeriod(period, btn) {
  btn.parentElement.querySelectorAll('.ct-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  let labels=DATA.footfall.labels, data=DATA.footfall.today;
  if(period==='week'){labels=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];data=[4200,5699,4800,5100,5500,2900,1800];document.getElementById('footfall-chart-sub').textContent='This week · Total: 30,000 · Avg: 4,285/day';}
  else if(period==='month'){labels=['W1','W2','W3','W4'];data=[28000,32000,30000,35000];document.getElementById('footfall-chart-sub').textContent='This month · Total: 125,000 · Peak week: W4';}
  else{document.getElementById('footfall-chart-sub').textContent='Peak: 2:00 PM · 847 people · Gate 2 busiest';}
  if(charts['footfallChart']){charts['footfallChart'].data.labels=labels;charts['footfallChart'].data.datasets[0].data=data;charts['footfallChart'].update();}
}

function setFFPeriod(period, btn) {
  btn.parentElement.querySelectorAll('.ct-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  const labels=period==='today'?DATA.footfall.labels:['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
  const data=period==='today'?DATA.footfall.today:[4200,5699,4800,5100,5500,2900,1800];
  if(charts['footfallChartFull']){charts['footfallChartFull'].data.labels=labels;charts['footfallChartFull'].data.datasets[0].data=data;charts['footfallChartFull'].update();}
}

function renderWaterChart(period) {
  const d=DATA.water;
  let labels, datasets;
  if(period==='day'){
    labels=d.day.labels;
    datasets=[
      {label:'Hostel A',data:d.day.hostelA,borderColor:'#3B82F6',backgroundColor:'rgba(59,130,246,.08)',tension:.4,fill:true},
      {label:'Hostel C',data:d.day.hostelC,borderColor:'#F04438',backgroundColor:'rgba(240,68,56,.08)',tension:.4,fill:true},
      {label:'Academic',data:d.day.academic,borderColor:'#12B76A',backgroundColor:'rgba(18,183,106,.08)',tension:.4,fill:true},
      {label:'Cafeteria',data:d.day.cafeteria,borderColor:'#F79009',backgroundColor:'rgba(247,144,9,.08)',tension:.4,fill:true}
    ];
  } else {
    labels=period==='week'?d.week.labels:d.month.labels;
    const vals=period==='week'?d.week.total:d.month.total;
    datasets=[{label:'Total Usage (L)',data:vals,borderColor:'#0BA5EC',backgroundColor:'rgba(11,165,236,.1)',tension:.4,fill:true}];
  }
  makeChart('waterChart','line',labels,datasets,{legend:true});
}

function setWaterPeriod(p, btn) {
  btn.parentElement.querySelectorAll('.ct-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  renderWaterChart(p);
}

let waterMode='normal';
function setWaterMode(mode, btn) {
  document.querySelectorAll('.sim-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  waterMode=mode;
  const rate=document.getElementById('waterRate');
  if(mode==='peak'){rate.value=180;document.getElementById('waterRateVal').textContent='180%';showToast('⚡ Peak load simulation active','#F79009');}
  else if(mode==='leak'){rate.value=200;document.getElementById('waterRateVal').textContent='200%';showToast('⚠️ Leak simulation: anomaly detected!','#F04438');}
  else{rate.value=100;document.getElementById('waterRateVal').textContent='100%';showToast('✅ Normal mode restored','#12B76A');}
  updateWaterSim();
}

function updateWaterSim() {
  const rate=+document.getElementById('waterRate').value;
  document.getElementById('waterRateVal').textContent=rate+'%';
  const factor=rate/100;
  if(charts['waterChart']){
    charts['waterChart'].data.datasets.forEach(ds=>{ ds.data=ds.data.map(v=>Math.round(v*factor)); });
    charts['waterChart'].update();
  }
}

/* ─── RENDER FUNCTIONS ─── */
function renderWaterZones() {
  const zones=[
    {label:'Hostel A',val:'18,400 L',pct:73,color:'linear-gradient(90deg,#0BA5EC,#3B82F6)',sub:'73% of daily quota'},
    {label:'Academic Block',val:'12,100 L',pct:48,color:'linear-gradient(90deg,#12B76A,#34D399)',sub:'48% of daily quota'},
    {label:'Cafeteria',val:'22,900 L',pct:91,color:'linear-gradient(90deg,#F79009,#FCD34D)',sub:'91% — approaching limit'},
    {label:'Hostel C',val:'34,000 L',pct:96,color:'linear-gradient(90deg,#F04438,#FB923C)',sub:'⚠ Possible leakage — anomaly flagged',extra:'<span class="tag t-rl" style="font-size:10px;padding:1px 6px">+25%</span>'}
  ];
  const el=document.getElementById('waterZones');
  if(el) el.innerHTML=zones.map(z=>`<div class="pi"><div class="ph"><div class="pl">${z.label}${z.extra||''}</div><div class="pv" style="color:${z.pct>90?'var(--red)':z.pct>70?'var(--amber)':'var(--green)'}">${z.val}</div></div><div class="pt"><div class="pf" data-w="${z.pct}" style="background:${z.color}"></div></div><div class="ps">${z.sub}</div></div>`).join('');
}

function renderWasteZones() {
  const el=document.getElementById('wasteZones');
  if(el) el.innerHTML=DATA.bins.slice(0,4).map(b=>`<div class="pi"><div class="ph"><div class="pl">${b.loc} — ${b.id}</div><div class="pv" style="color:${b.fill>85?'var(--red)':b.fill>70?'var(--amber)':'var(--green)'}">${b.fill}%</div></div><div class="pt"><div class="pf" data-w="${b.fill}" style="background:${b.fill>85?'linear-gradient(90deg,#F79009,#F04438)':b.fill>70?'var(--amber)':'var(--green)'}"></div></div><div class="ps">${b.overflow!=='—'?'Overflow: '+b.overflow:'Normal — no action needed'}</div></div>`).join('');
}

function renderWasteBinsDetail() {
  const el=document.getElementById('wasteBinsDetail');
  if(!el) return;
  el.innerHTML=DATA.bins.map(b=>`<div class="pi"><div class="ph"><div class="pl">${b.loc} — Bin ${b.id}</div><div style="display:flex;gap:8px;align-items:center"><div class="pv" style="color:${b.fill>85?'var(--red)':b.fill>70?'var(--amber)':'var(--green)'}">${b.fill}%</div><button onclick="markPickup('${b.id}')" style="font-size:10px;padding:2px 7px;border-radius:99px;background:var(--bl);border:1px solid var(--bm);color:var(--blue);cursor:pointer;font-weight:600">Schedule</button></div></div><div class="pt"><div class="pf" data-w="${b.fill}" style="background:${b.fill>85?'linear-gradient(90deg,#F79009,#F04438)':b.fill>70?'var(--amber)':'var(--green)'}"></div></div><div class="ps">Overflow est: ${b.overflow}</div></div>`).join('');
}

function simulateWaste() {
  DATA.bins.forEach(b=>{b.fill=Math.min(100,b.fill+Math.floor(Math.random()*8+3));});
  renderWasteBinsDetail();renderWasteZones();animateBars();
  showToast('⏱️ Simulated +1 hour of waste accumulation','#F79009');
}

function renderPickupSchedule() {
  const el=document.getElementById('pickupSchedule');
  if(!el) return;
  const schedule=DATA.bins.filter(b=>b.fill>70).sort((a,b)=>b.fill-a.fill).map(b=>({...b,time:b.fill>90?'ASAP':b.fill>80?'Within 2hr':'By Evening'}));
  el.innerHTML=`<table class="tbl"><thead><tr><th>Bin ID</th><th>Location</th><th>Fill Level</th><th>Overflow Est.</th><th>Recommended Pickup</th><th>Action</th></tr></thead><tbody>${schedule.map(s=>`<tr><td style="font-weight:700">${s.id}</td><td>${s.loc}</td><td><span style="font-weight:700;color:${s.fill>85?'var(--red)':'var(--amber)'}">${s.fill}%</span></td><td>${s.overflow}</td><td><span class="tag ${s.fill>90?'t-rl':s.fill>80?'t-al':'t-bl'}">${s.time}</span></td><td><button onclick="markPickup('${s.id}')" class="eq-chip t-gl">✓ Mark Done</button></td></tr>`).join('')}</tbody></table>`;
}

function markPickup(id) {
  const bin=DATA.bins.find(b=>b.id===id);
  if(bin){bin.fill=Math.floor(Math.random()*15+5);}
  renderWasteBinsDetail();renderWasteZones();renderPickupSchedule();animateBars();
  showToast(`✅ Bin ${id} marked as collected — fill reset`,'#12B76A');
  addLog(`Bin ${id} pickup confirmed`,'green');
}

function renderMaintTable() {
  const tbody=document.getElementById('maintTableBody');
  if(!tbody) return;
  tbody.innerHTML=DATA.equipment.map(e=>`<tr><td><div class="eq-name"><span>${e.type}</span>${e.name}</div><div class="eq-loc">${e.loc}</div></td><td><div style="font-size:13px;font-weight:800;color:${e.health>=80?'var(--green)':e.health>=50?'var(--amber)':'var(--red)'};font-family:'JetBrains Mono',monospace">${e.health}</div><div class="hs-bar"><div class="hs-fill" data-w="${e.health}" style="background:${e.health>=80?'var(--green)':e.health>=50?'var(--amber)':'var(--red)'}"></div></div></td><td><span class="eq-chip" style="background:${e.status==='normal'?'var(--gl)':e.status==='watch'?'var(--al)':'var(--rl)'};color:${e.status==='normal'?'#027A48':e.status==='watch'?'#B54708':'#B42318'}">${e.status==='normal'?'✓ Normal':e.status==='watch'?'! Watch':'⚠ Critical'}</span></td></tr>`).join('');
  const alerts=document.getElementById('maintAlerts');
  if(alerts){
    const critical=DATA.equipment.filter(e=>e.status==='critical');
    const watch=DATA.equipment.filter(e=>e.status==='watch');
    alerts.innerHTML=critical.map(e=>`<div class="ar a-rl"><span class="ai">🔴</span>${e.name} — heat anomaly. Failure in 4–7 days.<span class="at">4h</span></div>`).join('')+watch.map(e=>`<div class="ar a-al"><span class="ai">🟡</span>${e.name} vibration anomaly — schedule inspection.<span class="at">6h</span></div>`).join('');
  }
}

function renderEquipTable() {
  const tbody=document.getElementById('equipTable');
  if(!tbody) return;
  tbody.innerHTML=DATA.equipment.map(e=>`<tr><td><div class="eq-name"><span>${e.type}</span>${e.name}</div></td><td><div class="eq-loc">${e.loc}</div></td><td><div style="font-size:13px;font-weight:800;color:${e.health>=80?'var(--green)':e.health>=50?'var(--amber)':'var(--red)'};font-family:'JetBrains Mono',monospace">${e.health}/100</div><div class="hs-bar"><div class="hs-fill" data-w="${e.health}" style="background:${e.health>=80?'var(--green)':e.health>=50?'var(--amber)':'var(--red)'}"></div></div></td><td style="font-weight:600;font-size:12px">${e.rul}</td><td style="color:var(--t4);font-size:11.5px">${e.lastCheck}</td><td><span class="eq-chip" style="background:${e.status==='normal'?'var(--gl)':e.status==='watch'?'var(--al)':'var(--rl)'};color:${e.status==='normal'?'#027A48':e.status==='watch'?'#B54708':'#B42318'}">${e.status==='normal'?'✓ Normal':e.status==='watch'?'! Watch':'⚠ Critical'}</span></td><td><button onclick="scheduleService(${e.id})" class="eq-chip" style="background:var(--bl);color:#1D4ED8;cursor:pointer">🔧 Service</button></td></tr>`).join('');
}

function scheduleService(id) {
  const e=DATA.equipment.find(x=>x.id===id);
  if(e){e.health=Math.min(100,e.health+15);e.status=e.health>=80?'normal':e.health>=50?'watch':'critical';e.lastCheck=new Date().toISOString().split('T')[0];}
  renderEquipTable();
  if(charts['healthChart']){charts['healthChart'].data.datasets[0].data=DATA.equipment.map(e=>e.health);charts['healthChart'].update();}
  updateMaintBadge();
  showToast(`🔧 Service scheduled for ${e?.name}`,'#3B82F6');
  addLog(`Service scheduled: ${e?.name}`,'blue');
}

function updateMaintBadge() {
  const count=DATA.equipment.filter(e=>e.status!=='normal').length;
  document.getElementById('maintBadge').textContent=count;
  document.getElementById('sv-maint').textContent=count;
  document.getElementById('chip-maint').textContent=count+' Alerts';
  document.getElementById('qs-maint').textContent=count;
}

function renderRoomTable(filter='all') {
  const tbody=document.getElementById('roomTable');
  if(!tbody) return;
  const rooms=DATA.rooms.filter(r=>filter==='all'||r.status===filter);
  tbody.innerHTML=rooms.map((r,i)=>{
    const pct=Math.round((r.occ/r.cap)*100);
    return `<tr><td style="font-weight:700">${r.name}</td><td>${r.type}</td><td>${r.occ}/${r.cap} people</td><td><div style="display:flex;align-items:center;gap:7px"><div class="pt" style="width:70px;display:inline-block"><div class="pf" data-w="${pct}" style="background:${pct>80?'var(--purple)':pct>40?'var(--blue)':'var(--red)'}"></div></div><span style="font-size:11.5px;font-family:'JetBrains Mono',monospace;font-weight:700">${pct}%</span></div></td><td><span class="eq-chip" style="background:${r.status==='occupied'?'var(--pl)':r.status==='available'?'var(--gl)':'var(--rl)'};color:${r.status==='occupied'?'#6D28D9':r.status==='available'?'#027A48':'#B42318'}">${r.status==='occupied'?'Occupied':r.status==='available'?'Available':'Underused'}</span></td><td><button onclick="viewRoom(${i})" class="eq-chip" style="background:var(--bl);color:#1D4ED8;cursor:pointer">View</button></td></tr>`;
  }).join('');
  animateBars();
}

function filterRooms(val){renderRoomTable(val)}
function viewRoom(i){const r=DATA.rooms[i];showToast(`🏛️ ${r.name} — ${r.type}, ${r.occ}/${r.cap} people`,'#7F56D9');}

function renderCongestionZones() {
  const el=document.getElementById('congestionZones');
  if(!el) return;
  const zones=[{name:'Gate 1',count:312,pct:39,color:'var(--green)'},{name:'Gate 2',count:847,pct:106,color:'var(--red)'},{name:'Cafeteria Corridor',count:572,pct:71,color:'var(--amber)'},{name:'Library',count:210,pct:26,color:'var(--green)'},{name:'Parking',count:340,pct:43,color:'var(--blue)'},{name:'Hostel A',count:167,pct:21,color:'var(--green)'}];
  el.innerHTML=zones.map(z=>`<div class="pi"><div class="ph"><div class="pl">${z.name}</div><div class="pv" style="color:${z.color}">${z.count} pph</div></div><div class="pt"><div class="pf" data-w="${Math.min(z.pct,100)}" style="background:${z.color}"></div></div><div class="ps">${z.pct>100?'⚠ Above threshold':'Normal flow'}</div></div>`).join('');
}

function renderWaterBuildingDetail() {
  const el=document.getElementById('waterBuildingDetail');
  if(!el) return;
  const zones=[{label:'Hostel A',val:'18,400 L',pct:73,color:'linear-gradient(90deg,#0BA5EC,#3B82F6)',sub:'73% quota'},{label:'Academic Block',val:'12,100 L',pct:48,color:'linear-gradient(90deg,#12B76A,#34D399)',sub:'48% quota'},{label:'Cafeteria',val:'22,900 L',pct:91,color:'linear-gradient(90deg,#F79009,#FCD34D)',sub:'91% — near limit'},{label:'Hostel C',val:'34,000 L',pct:96,color:'linear-gradient(90deg,#F04438,#FB923C)',sub:'⚠ Leakage detected'}];
  el.innerHTML=zones.map(z=>`<div class="pi"><div class="ph"><div class="pl">${z.label}</div><div class="pv" style="color:${z.pct>90?'var(--red)':z.pct>70?'var(--amber)':'var(--green)'}">${z.val}</div></div><div class="pt"><div class="pf" data-w="${z.pct}" style="background:${z.color}"></div></div><div class="ps">${z.sub}</div></div>`).join('');
}

function renderWaterAnomalies() {
  const el=document.getElementById('waterAnomalies');
  if(!el) return;
  el.innerHTML=`<div class="ar a-rl"><span class="ai">🚨</span>Hostel C: consumption +25% vs last week. Isolation Forest flagged at 11:32 AM.<span class="at">Now</span></div><div class="ar a-al"><span class="ai">⚠️</span>Cafeteria: approaching daily quota (91%). Monitor closely.<span class="at">1h</span></div><div class="ar a-gl"><span class="ai">✅</span>Hostel A, Academic Block: within normal consumption patterns.<span class="at">Today</span></div><div class="ar a-bl"><span class="ai">🔮</span>ARIMA forecast: tomorrow demand 90.1k L (+3.1% vs today).<span class="at">Model</span></div>`;
}

function renderNoticeBoard() {
  const el=document.getElementById('noticeBoard');
  if(!el) return;
  el.innerHTML=DATA.notices.map((n,i)=>`<div class="ni" style="cursor:pointer" onclick="showToast('📋 ${n.title}','${n.color}')"><div class="nl"><div class="ndot" style="background:${n.color}"></div>${i<DATA.notices.length-1?'<div class="nline"></div>':''}</div><div style="flex:1"><div class="ntitle">${n.title}</div><div class="nmeta">${n.meta}</div></div><span class="ntag tag ${n.tagClass}">${n.tag}</span></div>`).join('');
}

function renderActivity() {
  const el=document.getElementById('activityFeed');
  if(!el) return;
  el.innerHTML=DATA.activity.slice(0,5).map(a=>`<div class="aci"><div class="acav" style="background:${a.bg}">${a.ico}</div><div><div class="actext">${a.text}</div><div class="actime">${a.time}</div></div></div>`).join('');
}

function renderSchedule() {
  const el=document.getElementById('scheduleItems');
  if(!el) return;
  el.innerHTML=DATA.schedule.map((s,i)=>`<div class="si"><div class="st">${s.time}</div><div class="sdc"><div class="sdot" style="background:${s.color}"></div>${i<DATA.schedule.length-1?`<div class="sline" style="background:${s.color}40"></div>`:''}</div><div><div class="stitle">${s.title}</div><div class="ssub">${s.sub}</div><span class="schip" style="${s.chipStyle}">${s.chip}</span></div></div>`).join('');
}

function renderNotifications() {
  const el=document.getElementById('notifList');
  if(!el) return;
  el.innerHTML=DATA.notifications.map((n,i)=>`<div class="notif-item ${n.unread?'unread':''}" onclick="readNotif(${i})"><div class="${n.unread?'notif-dot-unread':'notif-dot-read'}"></div><div><div class="notif-text">${n.text}</div><div class="notif-time">${n.time}</div></div><span class="notif-badge tag ${n.type==='red'?'t-rl':n.type==='amber'?'t-al':n.type==='green'?'t-gl':'t-bl'}">${n.type==='red'?'Alert':n.type==='amber'?'Warning':n.type==='green'?'Info':'Notice'}</span></div>`).join('');
}

function readNotif(i) {
  DATA.notifications[i].unread=false;
  renderNotifications();
  document.getElementById('notifCount').textContent=DATA.notifications.filter(n=>n.unread).length;
}

function markAllRead() {
  DATA.notifications.forEach(n=>n.unread=false);
  renderNotifications();
  document.getElementById('notifCount').textContent='0';
  showToast('✅ All notifications marked as read','#12B76A');
}

function renderSystemLogs() {
  const el=document.getElementById('systemLogs');
  if(!el) return;
  el.innerHTML=DATA.logLines.slice(-30).reverse().map(l=>`<div style="padding:7px 13px;border-bottom:1px solid var(--bdr2);display:flex;gap:10px;align-items:flex-start;font-size:11.5px"><span style="color:var(--t4);font-family:'JetBrains Mono',monospace;flex-shrink:0">${l.time}</span><span style="color:${l.color==='green'?'#027A48':l.color==='red'?'#B42318':l.color==='amber'?'#B54708':'#1A3A8F'};font-weight:600">${l.msg}</span></div>`).join('');
}

function addLog(msg, color='blue') {
  const now=new Date();
  DATA.logLines.push({time:`${now.getHours().toString().padStart(2,'0')}:${now.getMinutes().toString().padStart(2,'0')}:${now.getSeconds().toString().padStart(2,'0')}`,msg,color});
  renderSystemLogs();
}

function clearLogs(){DATA.logLines=[];renderSystemLogs();showToast('🗑️ Logs cleared','#667085');}

function renderScheduleModal() {
  const el=document.getElementById('scheduleModalContent');
  if(!el) return;
  el.innerHTML=DATA.bins.filter(b=>b.fill>70).sort((a,c)=>c.fill-a.fill).map(b=>`<div class="ar ${b.fill>90?'a-rl':b.fill>80?'a-al':'a-bl'}"><span class="ai">${b.fill>90?'🔴':b.fill>80?'🟡':'🔵'}</span><div><strong>Bin ${b.id} — ${b.loc}</strong><br><span style="opacity:.75">Fill: ${b.fill}% · Overflow: ${b.overflow}</span></div><span class="at" style="opacity:1;font-weight:700">${b.fill>90?'URGENT':b.fill>80?'Priority':'Schedule'}</span></div>`).join('');
}

/* ─── PIPELINE STEPS ─── */
const pipInfo={
  ingestion:'📷 Data Ingestion: CCTV RTSP streams captured at 5–10 FPS, resized to 640×640 for YOLO processing. CSV logs and synthetic datasets also loaded.',
  models:'🤖 AI Models: YOLOv8n for detection, DeepSORT for tracking, LSTM for footfall prediction, ARIMA/Prophet for water forecasting, Isolation Forest for anomaly detection.',
  db:'🗄️ Storage: Processed results stored in SQLite (dev) or PostgreSQL (prod). Heatmaps stored as CSV coordinates. Equipment metrics as time-series.',
  api:'🔌 FastAPI: REST API endpoints expose /footfall, /waste, /water, /occupancy, /maintenance. JSON responses consumed by the dashboard.',
  ui:'📊 Dashboard: Streamlit or React frontend fetches API data, renders real-time charts, heatmaps, alerts and exports PDF/Excel reports.'
};

function showPipStep(step) {
  const el=document.getElementById('pipDetail');
  el.style.display='flex';
  el.innerHTML=`<span class="ai">ℹ️</span>${pipInfo[step]}<span class="at" onclick="this.parentElement.style.display='none'" style="cursor:pointer;padding-left:10px">✕</span>`;
  showToast('ℹ️ '+step.charAt(0).toUpperCase()+step.slice(1)+' details loaded','#2563EB');
}

/* ─── NAVIGATION ─── */
function switchTab(tab, sbEl, tabEl) {
  document.querySelectorAll('.tab-panel').forEach(p=>p.classList.remove('active'));
  document.querySelectorAll('.page-tab').forEach(t=>t.classList.remove('active'));
  document.querySelectorAll('.sb-item').forEach(i=>i.classList.remove('active'));
  const panel=document.getElementById('panel-'+tab);
  if(panel) panel.classList.add('active');
  if(tabEl) tabEl.classList.add('active');
  else {
    const tabs=document.querySelectorAll('.page-tab');
    const map={overview:0,footfall:1,waste:2,water:3,occupancy:4,maintenance:5,pipeline:6};
    if(tabs[map[tab]]) tabs[map[tab]].classList.add('active');
  }
  if(sbEl) sbEl.classList.add('active');
  const titles={overview:'Command Dashboard',footfall:'Footfall & Mobility',waste:'Waste Management',water:'Water Analytics',occupancy:'Space Occupancy',maintenance:'Predictive Maintenance',pipeline:'System Pipeline'};
  document.getElementById('pageTitle').textContent=titles[tab]||'Dashboard';
  document.getElementById('pageSub').textContent='Platform › '+titles[tab];
  setTimeout(()=>{animateBars();renderPanelData(tab);},50);
  if(window.innerWidth<=700) closeSidebar();
  addLog('Navigated to '+titles[tab],'blue');
  window.scrollTo({top:0,behavior:'smooth'});
}

function renderPanelData(tab) {
  if(tab==='overview'){renderMaintTable();renderWaterZones();renderWasteZones();}
  else if(tab==='waste'){renderWasteBinsDetail();renderPickupSchedule();}
  else if(tab==='water'){renderWaterBuildingDetail();renderWaterAnomalies();}
  else if(tab==='occupancy'){renderRoomTable();}
  else if(tab==='maintenance'){renderEquipTable();}
  else if(tab==='footfall'){renderCongestionZones();}
}

function navTo(tab,el){switchTab(tab,el);}

/* ─── MODALS ─── */
function openModal(id) {
  document.getElementById(id).classList.add('open');
  if(id==='scheduleModal') renderScheduleModal();
  if(id==='alertsModal') renderAlertsModal();
  if(id==='noticesModal') renderNoticesModal();
  if(id==='activityModal') renderActivityModal();
}
function closeModal(id){document.getElementById(id).classList.remove('open');}
document.querySelectorAll('.modal-overlay').forEach(o=>o.addEventListener('click',e=>{if(e.target===o)o.classList.remove('open');}));

function renderAlertsModal() {
  document.getElementById('alertsModalBody').innerHTML=`<div class="ar a-rl"><span class="ai">🚨</span>Hostel C water consumption anomaly (+25%) — Isolation Forest alert.<span class="at">5m</span></div><div class="ar a-rl"><span class="ai">🔴</span>Projector P3 heat pattern abnormal — failure in 4–7 days (LSTM).<span class="at">4h</span></div><div class="ar a-al"><span class="ai">🟡</span>Cafeteria Bin C1 at 92% — overflow predicted 3:40 PM.<span class="at">6h</span></div><div class="ar a-al"><span class="ai">⚠️</span>Lab Server vibration anomaly — schedule inspection.<span class="at">6h</span></div><div class="ar a-bl"><span class="ai">📊</span>Weekly footfall increased 12.4% compared to last week.<span class="at">1d</span></div>`;
}

function renderNoticesModal() {
  document.getElementById('noticesModalBody').innerHTML=DATA.notices.map(n=>`<div class="ar a-bl" style="margin-bottom:10px"><span class="ai">📋</span><div><strong>${n.title}</strong><br><span style="opacity:.75">${n.meta}</span></div><span class="ntag tag ${n.tagClass}">${n.tag}</span></div>`).join('');
}

function renderActivityModal() {
  document.getElementById('activityModalBody').innerHTML=DATA.activity.map(a=>`<div class="aci"><div class="acav" style="background:${a.bg}">${a.ico}</div><div><div class="actext">${a.text}</div><div class="actime">${a.time}</div></div></div>`).join('');
}

/* ─── ADD FUNCTIONS ─── */
function addEquipment() {
  const name=document.getElementById('eq-name').value.trim();
  const type=document.getElementById('eq-type').value;
  const loc=document.getElementById('eq-loc').value.trim();
  const health=+document.getElementById('eq-health').value;
  if(!name||!loc){showToast('⚠️ Please fill all fields','#F79009');return;}
  const icons={'AC Unit':'❄️','Projector':'📽️','Server':'🖥️','LED Array':'💡','Elevator':'🛗'};
  DATA.equipment.push({id:Date.now(),name,type:icons[type]||'⚙️',loc,health,rul:'—',lastCheck:new Date().toISOString().split('T')[0],status:health>=80?'normal':health>=50?'watch':'critical'});
  renderEquipTable();
  if(charts['healthChart']){charts['healthChart'].data.labels=DATA.equipment.map(e=>e.name);charts['healthChart'].data.datasets[0].data=DATA.equipment.map(e=>e.health);charts['healthChart'].data.datasets[0].backgroundColor=DATA.equipment.map(e=>e.health>=80?'#12B76A':e.health>=50?'#F79009':'#F04438');charts['healthChart'].update();}
  closeModal('addEquipModal');showToast('✅ Equipment added: '+name,'#12B76A');
  addLog('Equipment added: '+name,'green');
}

function addRoom() {
  const name=document.getElementById('rm-name').value.trim();
  const type=document.getElementById('rm-type').value;
  const cap=+document.getElementById('rm-cap').value;
  if(!name){showToast('⚠️ Enter room name','#F79009');return;}
  DATA.rooms.push({name,type,cap,occ:0,status:'available'});
  renderRoomTable();closeModal('addRoomModal');showToast('✅ Room added: '+name,'#12B76A');
  addLog('Room added: '+name,'green');
}

function addZone() {
  const el=document.getElementById('zone-name');
  if(el&&el.value.trim()){DATA.zones.push(el.value.trim());showToast('✅ Zone added: '+el.value,'#12B76A');addLog('Camera zone added: '+el.value,'blue');}
  closeModal('zoneModal');closeModal('footfallModal');
}

function saveMetrics(){closeModal('metricsModal');showToast('✅ Metrics configuration saved','#12B76A');addLog('Metrics configuration updated','blue');}

function generateReport() {
  const type=document.getElementById('reportType').value;
  closeModal('reportModal');showToast('📥 Generating '+type+' report...','#3B82F6');
  setTimeout(()=>showToast('✅ Report ready for download','#12B76A'),1500);
  addLog('Report generated: '+type,'green');
}

/* ─── NOTIFICATIONS ─── */
function toggleNotif(){document.getElementById('notifPanel').classList.toggle('open');renderNotifications();}

/* ─── SIDEBAR (mobile) ─── */
function toggleSidebar(){document.getElementById('sidebar').classList.toggle('open');document.getElementById('sbOverlay').classList.toggle('open');}
function closeSidebar(){document.getElementById('sidebar').classList.remove('open');document.getElementById('sbOverlay').classList.remove('open');}

/* ─── SEARCH ─── */
const searchItems=[
  {icon:'👣',title:'Footfall Analytics',sub:'View footfall trends',action:()=>switchTab('footfall')},
  {icon:'🗑️',title:'Waste Management',sub:'Bin fill levels & schedules',action:()=>switchTab('waste')},
  {icon:'💧',title:'Water Usage',sub:'Consumption & anomalies',action:()=>switchTab('water')},
  {icon:'🏛️',title:'Occupancy',sub:'Room utilization maps',action:()=>switchTab('occupancy')},
  {icon:'⚙️',title:'Maintenance',sub:'Equipment health & alerts',action:()=>switchTab('maintenance')},
  {icon:'⚡',title:'Pipeline',sub:'System data flow',action:()=>switchTab('pipeline')},
  {icon:'📋',title:'Generate Report',sub:'Export analytics report',action:()=>openModal('reportModal')},
  {icon:'⚙️',title:'Settings',sub:'Configure platform',action:()=>openModal('settingsModal')}
];

function doSearch(val) {
  const res=document.getElementById('searchResults');
  if(!val.trim()){res.classList.remove('open');return;}
  const matches=searchItems.filter(i=>i.title.toLowerCase().includes(val.toLowerCase())||i.sub.toLowerCase().includes(val.toLowerCase()));
  if(!matches.length){res.classList.remove('open');return;}
  res.innerHTML=matches.map((m,i)=>`<div class="sr-item" onclick="searchItems[${i}].action();document.getElementById('searchInput').value='';document.getElementById('searchResults').classList.remove('open')"><span class="sr-icon">${m.icon}</span><div><div class="sr-title">${m.title}</div><div class="sr-sub">${m.sub}</div></div></div>`).join('');
  res.classList.add('open');
}

document.addEventListener('click',e=>{if(!e.target.closest('.search-wrap'))document.getElementById('searchResults').classList.remove('open');});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){document.querySelectorAll('.modal-overlay').forEach(m=>m.classList.remove('open'));document.getElementById('notifPanel').classList.remove('open');closeSidebar();}});

/* ─── CALENDAR ─── */
function selectDay(el){document.querySelectorAll('.cal-day').forEach(d=>d.classList.remove('today'));el.classList.add('today');showToast('📅 June '+el.querySelector('.cdd').textContent+' selected','#2563EB');}

/* ─── PROGRESS BAR ANIMATION ─── */
function animateBars() {
  document.querySelectorAll('.pf[data-w], .stat-bar-fill[data-w], .hs-fill[data-w]').forEach(b=>{
    const w=b.getAttribute('data-w');
    b.style.width='0';
    requestAnimationFrame(()=>requestAnimationFrame(()=>{b.style.width=w+'%';}));
  });
}

/* ─── TOAST ─── */
function showToast(msg, color='#2563EB') {
  const wrap=document.getElementById('toastWrap');
  const t=document.createElement('div');
  t.className='toast';
  t.innerHTML=`<span>${msg}</span><span class="toast-close" onclick="this.parentElement.remove()">✕</span>`;
  t.style.borderLeft=`3px solid ${color}`;
  wrap.appendChild(t);
  setTimeout(()=>t.style.opacity='0',3200);
  setTimeout(()=>t.remove(),3500);
}

/* ─── REFRESH ─── */
function doRefresh() {
  const btn=document.getElementById('rfBtn');
  btn.textContent='↻ Refreshing...';btn.style.opacity='.6';
  // Try to refresh from API first
  refreshDataFromAPI().then(() => {
    // Fallback to simulation if API fails
    DATA.bins.forEach(b=>{b.fill=Math.min(100,b.fill+Math.floor(Math.random()*3));});
    DATA.equipment.forEach(e=>{if(e.status==='critical')e.health=Math.max(0,e.health-1);});
    setTimeout(()=>{
      btn.textContent='↻ Refresh Now';btn.style.opacity='1';
      const now=new Date();
      document.getElementById('syncTime').textContent=now.toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'});
      showToast('✅ Data refreshed','#12B76A');
      addLog('Data refresh completed','green');
      renderMaintTable();renderWaterZones();renderWasteZones();
      animateBars();
    },500);
  }).catch(() => {
    // Fallback simulation
    DATA.bins.forEach(b=>{b.fill=Math.min(100,b.fill+Math.floor(Math.random()*3));});
    DATA.equipment.forEach(e=>{if(e.status==='critical')e.health=Math.max(0,e.health-1);});
    setTimeout(()=>{
      btn.textContent='↻ Refresh Now';btn.style.opacity='1';
      const now=new Date();
      document.getElementById('syncTime').textContent=now.toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'});
      showToast('✅ Data refreshed (offline mode)','#12B76A');
      addLog('Data refresh completed','green');
      renderMaintTable();renderWaterZones();renderWasteZones();
      animateBars();
    },500);
  });
}

function exportData(type){showToast('📥 Exporting '+type+' data as CSV...','#3B82F6');setTimeout(()=>showToast('✅ Export complete','#12B76A'),1200);addLog('Data exported: '+type,'green');}

/* ─── LIVE SIMULATION ─── */
function startLiveSim() {
  setInterval(()=>{
    const now=new Date();
    document.getElementById('syncTime').textContent=now.toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'});
    const hr=now.getHours();
    const base=[120,180,350,520,680,730,610,590,847,760,620,450,280,95];
    const idx=Math.min(hr-6,base.length-1);
    if(idx>=0){
      const newVal=base[idx]+Math.floor(Math.random()*40-20);
      if(charts['footfallChart']){charts['footfallChart'].data.datasets[0].data[idx]=newVal;charts['footfallChart'].update('none');}
    }
    addLog('Live data sync at '+now.toLocaleTimeString(),'blue');
  },30000);
}

/* ─── INIT ─── */
window.addEventListener('load',()=>{
  const now=new Date();
  document.getElementById('syncTime').textContent=now.toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'});
  renderNoticeBoard();renderActivity();renderSchedule();renderNotifications();
  renderWaterZones();renderWasteZones();renderMaintTable();
  initCharts();
  setTimeout(animateBars,300);
  ['System initialized','Footfall model loaded: YOLOv8n','Water anomaly check: Isolation Forest active','Waste prediction model ready','Dashboard serving on port 8501'].forEach((m,i)=>setTimeout(()=>addLog(m,'green'),i*200));
  
  // Try to load data from API in background
  refreshDataFromAPI().catch(() => {
    console.log('Running in offline mode - using static data');
  });
  
  startLiveSim();
});

/* ─── UPGRADE MODAL FUNCTIONALITY ─── */
// Initialize when DOM is ready
document.addEventListener("DOMContentLoaded", function() {
    // Open upgrade modal
    var upgradeBtn = document.getElementById("upgradeProBtn");
    if (upgradeBtn) {
        upgradeBtn.onclick = function() {
            document.getElementById("upgradeModal").style.display = "block";
        };
    }

    // Close upgrade modal (X button)
    var closeBtn = document.querySelector("#upgradeModal .close-modal");
    if (closeBtn) {
        closeBtn.onclick = function() {
            document.getElementById("upgradeModal").style.display = "none";
        };
    }

    // Cancel button
    var cancelBtn = document.querySelector("#upgradeModal .cancel-btn");
    if (cancelBtn) {
        cancelBtn.onclick = function() {
            document.getElementById("upgradeModal").style.display = "none";
        };
    }

    // Close modal when clicking outside
    var upgradeModal = document.getElementById("upgradeModal");
    if (upgradeModal) {
        upgradeModal.onclick = function(e) {
            if (e.target.id === "upgradeModal") {
                document.getElementById("upgradeModal").style.display = "none";
            }
        };
    }

    // Plan selection - Updated for 3 plans
    window.selectedPlan = null;
    window.selectedPlanName = null;

    var planPrices = {
        'starter': { monthly: 149, yearly: 1499, name: 'Starter' },
        'pro': { monthly: 399, yearly: 3999, name: 'Pro' },
        'enterprise': { monthly: 999, yearly: 9999, name: 'Enterprise' }
    };

    var planButtons = document.querySelectorAll(".select-plan");
    planButtons.forEach(function(btn) {
        btn.onclick = function() {
            // Remove active class from all plan buttons
            planButtons.forEach(function(b) {
                b.style.background = "";
                var planType = b.getAttribute("data-plan");
                b.textContent = "Select " + planType.charAt(0).toUpperCase() + planType.slice(1);
            });
            // Add active style to clicked button
            var plan = btn.getAttribute("data-plan");
            btn.style.background = "var(--purple)";
            btn.textContent = "✓ Selected";
            window.selectedPlan = plan;
            window.selectedPlanName = planPrices[plan].name;
            showToast("✓ Selected: " + window.selectedPlanName + " plan", "#12B76A");
        };
    });

    // UPI Payment Configuration
    window.UPI_API_BASE = "http://localhost:5000";

    // Confirm upgrade with UPI Payment
    var confirmBtn = document.querySelector("#upgradeModal .confirm-btn");
    if (confirmBtn) {
        confirmBtn.onclick = async function() {
            if (!window.selectedPlan) {
                showToast("⚠️ Please select a plan first!", "#F79009");
                return;
            }

            var amount = planPrices[window.selectedPlan].monthly;
            var planName = planPrices[window.selectedPlan].name;
            
            showToast("⏳ Creating payment link...", "#3B82F6");

            try {
                var response = await fetch(window.UPI_API_BASE + "/create-upi", {
                    method: "POST",
                    headers: { 
                        "Content-Type": "application/json" 
                    },
                    body: JSON.stringify({ 
                        amount: amount, 
                        plan: window.selectedPlan 
                    })
                });

                var data = await response.json();

                if (data.success) {
                    // Show payment modal with QR code
                    showUPIPaymentModal(data, planName, amount);
                } else {
                    showToast("❌ Payment link creation failed: " + (data.message || "Unknown error"), "#F04438");
                }

            } catch (error) {
                console.error("UPI Payment Error:", error);
                // Fallback: Show demo payment modal if backend is not running
                showDemoPaymentModal(window.selectedPlan, planName, amount);
            }
        };
    }
});

// Show UPI Payment Modal with QR Code
function showUPIPaymentModal(paymentData, planName, amount) {
    // Remove existing payment modal if any
    const existingModal = document.getElementById("paymentModal");
    if (existingModal) existingModal.remove();

    // Create payment modal
    const paymentModal = document.createElement("div");
    paymentModal.id = "paymentModal";
    paymentModal.className = "modal-overlay open";
    paymentModal.innerHTML = `
        <div class="modal" style="max-width:400px">
            <div class="modal-header">
                <div class="modal-title">💳 UPI Payment</div>
                <div class="modal-close" onclick="closePaymentModal()">✕</div>
            </div>
            <div class="modal-body" style="text-align:center">
                <div style="margin-bottom:20px">
                    <span class="tag t-${selectedPlan === 'monthly' ? 'bl' : 'gl'}">${planName} Plan</span>
                    <h2 style="margin:10px 0;color:var(--t1)">₹${amount}</h2>
                </div>
                
                <div style="background:#fff;padding:20px;border-radius:12px;display:inline-block;margin:15px 0">
                    <img src="${paymentData.qrCode}" width="200" alt="QR Code" style="display:block;margin:0 auto">
                </div>
                
                <p style="font-size:13px;color:var(--t3);margin:15px 0">
                    Scan QR with any UPI App<br>
                    <strong>GPay · PhonePe · Paytm · BHIM</strong>
                </p>
                
                <div style="background:var(--bdr2);padding:12px;border-radius:8px;margin:15px 0">
                    <div style="font-size:11px;color:var(--t4)">Pay to UPI ID</div>
                    <div style="font-weight:600;font-family:'JetBrains Mono',monospace">${paymentData.upiID}</div>
                </div>
                
                <div style="display:flex;gap:10px;margin-top:20px">
                    <button class="btn btn-secondary" style="flex:1" onclick="closePaymentModal()">Cancel</button>
                    <button class="btn btn-primary" style="flex:1" onclick="openUPIApp('${paymentData.upiLink}')">📱 Open App</button>
                </div>
            </div>
        </div>
    `;
    
    document.body.appendChild(paymentModal);
    closeModal("upgradeModal");
    showToast("✅ Payment link generated!", "#12B76A");
}

// Show Demo Payment Modal (when backend is not running)
function showDemoPaymentModal(plan, planName, amount) {
    const existingModal = document.getElementById("paymentModal");
    if (existingModal) existingModal.remove();

    const paymentModal = document.createElement("div");
    paymentModal.id = "paymentModal";
    paymentModal.className = "modal-overlay open";
    paymentModal.innerHTML = `
        <div class="modal" style="max-width:400px">
            <div class="modal-header">
                <div class="modal-title">💳 Demo Payment</div>
                <div class="modal-close" onclick="closePaymentModal()">✕</div>
            </div>
            <div class="modal-body" style="text-align:center">
                <div style="margin-bottom:20px">
                    <span class="tag t-${plan === 'monthly' ? 'bl' : 'gl'}">${planName} Plan</span>
                    <h2 style="margin:10px 0;color:var(--t1)">₹${amount}</h2>
                </div>
                
                <div style="background:#f0f0f0;padding:30px;border-radius:12px;margin:15px 0">
                    <div style="font-size:40px;margin-bottom:10px">📱</div>
                    <p style="font-size:14px;color:var(--t3)">Demo Mode</p>
                    <p style="font-size:12px;color:var(--t4)">UPI Backend not running</p>
                </div>
                
                <p style="font-size:13px;color:var(--t3);margin:15px 0">
                    To enable real payments:<br>
                    1. Install dependencies: <code>npm install</code><br>
                    2. Run: <code>node upi.js</code>
                </p>
                
                <div style="display:flex;gap:10px;margin-top:20px">
                    <button class="btn btn-secondary" style="flex:1" onclick="closePaymentModal()">Cancel</button>
                    <button class="btn btn-primary" style="flex:1" onclick="simulatePayment('${plan}')">✅ Simulate</button>
                </div>
            </div>
        </div>
    `;
    
    document.body.appendChild(paymentModal);
    closeModal("upgradeModal");
}

// Open UPI App
function openUPIApp(upiLink) {
    window.location.href = upiLink;
    showToast("📱 Opening UPI App...", "#3B82F6");
}

// Close Payment Modal
function closePaymentModal() {
    const modal = document.getElementById("paymentModal");
    if (modal) {
        modal.classList.remove("open");
        setTimeout(() => modal.remove(), 300);
    }
}

// Simulate Payment (for demo purposes)
function simulatePayment(plan) {
    const planName = plan === "monthly" ? "Monthly" : "Yearly";
    closePaymentModal();
    showToast(`✅ Payment successful! Upgraded to ${planName} plan!`, "#12B76A");
    addLog(`User upgraded to ${planName} plan`, "green");
}
