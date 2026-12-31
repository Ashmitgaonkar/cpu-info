from flask import Flask, jsonify
import psutil, platform, os, time

app = Flask(__name__)

def cpu_details():
    d = {}
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if ":" in line:
                    k, v = line.split(":", 1)
                    d.setdefault(k.strip(), v.strip())
    except Exception:
        pass
    return d

@app.route("/api/cpu")
def cpu_info():
    info = cpu_details()
    freq = psutil.cpu_freq()
    stats = psutil.cpu_stats()
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    temp = None
    try:
        temps = psutil.sensors_temperatures()
        if temps:
            t = list(temps.values())[0][0].current
            if 0 < t < 120:
                temp = round(t, 1)
    except Exception:
        pass
    try:
        load = [round(x, 2) for x in psutil.getloadavg()]
    except Exception:
        load = None
    up = int(time.time() - psutil.boot_time())
    return jsonify({
        "name": info.get("model name") or platform.processor() or platform.machine(),
                "vendor": info.get("vendor_id", "Unknown").replace("Authentic", "").replace("Genuine", ""),
        "family": info.get("cpu family"), "model": info.get("model"),
        "stepping": info.get("stepping"),
        "cache": info.get("cache size"),
        "system": platform.system() + " " + platform.release(),
        "architecture": platform.machine(),
        "physical_cores": psutil.cpu_count(logical=False),
        "total_cores": psutil.cpu_count(logical=True),
        "usage": psutil.cpu_percent(interval=0.3),
        "per_core": psutil.cpu_percent(interval=0.3, percpu=True),
        "frequency_mhz": round(freq.current) if freq else None,
        "min_frequency_mhz": round(freq.min) if freq and freq.min else None,
        "max_frequency_mhz": round(freq.max) if freq and freq.max else None,
        "temperature": temp,
        "load_average": load,
        "uptime": f"{up//3600}h {(up%3600)//60}m",
        "context_switches": stats.ctx_switches,
        "interrupts": stats.interrupts,
        "ram_total_gb": round(mem.total / 1e9, 1),
        "ram_used_gb": round(mem.used / 1e9, 1),
        "ram_used_percent": mem.percent,
        "swap_total_gb": round(swap.total / 1e9, 1),
        "swap_used_percent": swap.percent,
    })

@app.route("/")
def home():
    return """
    <html><head><title>CPU Info</title>
    <meta name='viewport' content='width=device-width, initial-scale=1'>
    <style>
    body{font-family:Arial;background:linear-gradient(135deg,#1a0033,#000,#4b0082);
         color:white;margin:0;padding:20px;text-align:center}
    .wrap{display:flex;flex-wrap:wrap;justify-content:center;gap:20px}
    .card{background:rgba(128,0,255,.18);border:1px solid #9d4edd;border-radius:15px;
          padding:20px;width:360px;text-align:left}
    .bar{background:#333;border-radius:10px;height:14px;overflow:hidden;margin:3px 0 8px}
    .fill{background:linear-gradient(90deg,#9d4edd,#ff1493);height:100%;transition:width .5s}
    #model{width:380px;height:380px;cursor:grab}
    td{padding:3px 8px 3px 0}
    </style></head><body>
    <h1>🖥️ My CPU</h1>
    <div class='wrap'>
        <div class='card' id='visitor'>Tumhara device padh raha hu...</div>
        <div><div id='model'></div><p>Drag the chip to rotate it 👆</p></div>
    </div>
    <script src='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js'></script>
    <script>
    let scene = new THREE.Scene();
    let camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
    camera.position.set(4.2, 4.2, 6); camera.lookAt(0, 0, 0);
    let renderer = new THREE.WebGLRenderer({alpha:true, antialias:true});
    renderer.setSize(380, 380);
    document.getElementById('model').appendChild(renderer.domElement);
    scene.add(new THREE.AmbientLight(0xffffff, 0.65));
    let l1 = new THREE.PointLight(0xffffff, 1.2); l1.position.set(5,6,5); scene.add(l1);
    let l2 = new THREE.PointLight(0x9d4edd, 0.9); l2.position.set(-5,3,-4); scene.add(l2);

    // circuit board texture
    function boardTexture(){
        let c=document.createElement('canvas'); c.width=c.height=512;
        let g=c.getContext('2d');
        g.fillStyle='#0a5c2e'; g.fillRect(0,0,512,512);
        g.strokeStyle='#0e7a3c'; g.lineWidth=3;
        for(let i=0;i<70;i++){
            g.beginPath();
            let x=Math.random()*512, y=Math.random()*512;
            g.moveTo(x,y); g.lineTo(x+(Math.random()*160-80),y);
            g.lineTo(x+(Math.random()*160-80), y+(Math.random()*160-80)); g.stroke();
            g.fillStyle='#d4af37'; g.beginPath();
            g.arc(x,y,4,0,7); g.fill();
        }
        return new THREE.CanvasTexture(c);
    }
    // metal plate texture with engraved text
    let plateCanvas=document.createElement('canvas');
    plateCanvas.width=plateCanvas.height=512;
    let plateTex=new THREE.CanvasTexture(plateCanvas);
    function drawPlate(name, vendor){
        let g=plateCanvas.getContext('2d');
        let grad=g.createLinearGradient(0,0,512,512);
        grad.addColorStop(0,'#e8e8e8'); grad.addColorStop(.5,'#b8b8b8');
        grad.addColorStop(1,'#d8d8d8');
        g.fillStyle=grad; g.fillRect(0,0,512,512);
        g.strokeStyle='#999'; g.lineWidth=4; g.strokeRect(18,18,476,476);
        g.fillStyle='#555'; g.textAlign='center';
        g.font='bold 44px Arial'; g.fillText(vendor||'CPU',256,150);
        g.font='26px Arial';
        let words=(name||'').split(' '), line='', y=230;
        for(let w of words){
            if((line+' '+w).length>24){g.fillText(line,256,y); y+=38; line=w;}
            else line=line?line+' '+w:w;
        }
        g.fillText(line,256,y);
        g.font='22px Arial'; g.fillStyle='#777';
        g.fillText('SOCKET LGA • MADE FOR ASHMIT',256,430);
        // gold corner triangle, like a real CPU
        g.fillStyle='#d4af37'; g.beginPath();
        g.moveTo(18,494); g.lineTo(80,494); g.lineTo(18,432); g.fill();
        plateTex.needsUpdate=true;
    }
    drawPlate('Loading...','CPU');

    let cpu=new THREE.Group();
    let board=new THREE.Mesh(new THREE.BoxGeometry(3.6,0.14,3.6),
        new THREE.MeshStandardMaterial({map:boardTexture(), roughness:.6}));
    cpu.add(board);
    // black frame under the plate
    let frame=new THREE.Mesh(new THREE.BoxGeometry(2.5,0.16,2.5),
        new THREE.MeshStandardMaterial({color:0x1a1a1a, roughness:.5}));
    frame.position.y=0.14; cpu.add(frame);
    // metal heat spreader plate
    let plateMat=new THREE.MeshStandardMaterial(
        {map:plateTex, metalness:.85, roughness:.3, emissive:0x220044});
    let plate=new THREE.Mesh(new THREE.BoxGeometry(2.3,0.22,2.3),
        [new THREE.MeshStandardMaterial({color:0xc0c0c0,metalness:.9,roughness:.3}),
         new THREE.MeshStandardMaterial({color:0xc0c0c0,metalness:.9,roughness:.3}),
         plateMat,
         new THREE.MeshStandardMaterial({color:0x888888}),
         new THREE.MeshStandardMaterial({color:0xc0c0c0,metalness:.9,roughness:.3}),
         new THREE.MeshStandardMaterial({color:0xc0c0c0,metalness:.9,roughness:.3})]);
    plate.position.y=0.32; cpu.add(plate);
    // corner screws
    let screwMat=new THREE.MeshStandardMaterial({color:0xdddddd,metalness:1,roughness:.2});
    for(let sx of [-1,1]) for(let sz of [-1,1]){
        let s=new THREE.Mesh(new THREE.CylinderGeometry(0.11,0.11,0.07,20),screwMat);
        s.position.set(sx*1.6,0.1,sz*1.6); cpu.add(s);
        let slot=new THREE.Mesh(new THREE.BoxGeometry(0.16,0.02,0.035),
            new THREE.MeshStandardMaterial({color:0x555555}));
        slot.position.set(sx*1.6,0.145,sz*1.6); slot.rotation.y=sx*sz; cpu.add(slot);
    }
    // small capacitors around the plate
    let capMat=new THREE.MeshStandardMaterial({color:0x8a6d2f,metalness:.8,roughness:.4});
    for(let i=0;i<28;i++){
        let side=i%4, pos=-1.35+(i%7)*0.45;
        let cap=new THREE.Mesh(new THREE.BoxGeometry(0.16,0.12,0.1),capMat);
        if(side==0)cap.position.set(pos,0.12,1.48);
        if(side==1)cap.position.set(pos,0.12,-1.48);
        if(side==2){cap.position.set(1.48,0.12,pos);cap.rotation.y=Math.PI/2;}
        if(side==3){cap.position.set(-1.48,0.12,pos);cap.rotation.y=Math.PI/2;}
        cpu.add(cap);
    }
    scene.add(cpu);

    let dragging=false,lastX=0,lastY=0;
    renderer.domElement.addEventListener('pointerdown',e=>{
        dragging=true;lastX=e.clientX;lastY=e.clientY;});
    window.addEventListener('pointerup',()=>dragging=false);
    window.addEventListener('pointermove',e=>{
        if(!dragging)return;
        cpu.rotation.y+=(e.clientX-lastX)*0.01;
        cpu.rotation.x+=(e.clientY-lastY)*0.01;
        lastX=e.clientX;lastY=e.clientY;
    });
    (function animate(){
        requestAnimationFrame(animate);
        if(!dragging)cpu.rotation.y+=0.008;
        renderer.render(scene,camera);
    })();
    async function visitor(){
        let ua = navigator.userAgent;
        let system = "Pata nahi";
        if (ua.includes("Windows")) system = "Windows PC";
        else if (ua.includes("Android")) system = "Android phone";
        else if (ua.includes("iPhone") || ua.includes("iPad")) system = "iPhone / iPad";
        else if (ua.includes("Mac")) system = "Mac";
        else if (ua.includes("Linux")) system = "Linux";
        let browser = "Pata nahi";
        if (ua.includes("Edg")) browser = "Edge";
        else if (ua.includes("Chrome")) browser = "Chrome";
        else if (ua.includes("Firefox")) browser = "Firefox";
        else if (ua.includes("Safari")) browser = "Safari";
        let battery = "";
        try {
            let b = await navigator.getBattery();
            battery = Math.round(b.level * 100) + "%" + (b.charging ? " (charge ho raha hai)" : "");
        } catch(e) {}
        let net = navigator.connection ? navigator.connection.effectiveType : "";
        let row = (k,v) => v ? "<tr><td><b>"+k+"</b></td><td>"+v+"</td></tr>" : "";
        document.getElementById('visitor').innerHTML =
            "<h3>📱 Tumhara Device</h3><table>" +
            row("Device", system) +
            row("Browser", browser) +
            row("CPU cores", navigator.hardwareConcurrency) +
            row("RAM (lagbhag)", navigator.deviceMemory ? navigator.deviceMemory + " GB ya zyada" : null) +
            row("Screen", screen.width + " x " + screen.height) +
            row("Battery", battery) +
            row("Network", net) +
            row("Bhasha", navigator.language) +
            row("Chhune wali screen", navigator.maxTouchPoints > 0 ? "Haan" : "Nahi") +
            "</table><p>CPU ka naam browser chhupata hai, isliye wo yaha nahi aa sakta.</p>";
    }
    visitor();
    let plateDone=false;
    async function load(){
        let d=await (await fetch('/api/cpu')).json();
        if(!plateDone){drawPlate(d.name,d.vendor);plateDone=true;}
        let cores=d.per_core.map((u,i)=>
            "Core "+(i+1)+": "+u+"%<div class='bar'>"+
            "<div class='fill' style='width:"+u+"%'></div></div>").join("");
        let row=(k,v)=>v? "<tr><td><b>"+k+"</b></td><td>"+v+"</td></tr>" : "";
        document.getElementById('info').innerHTML=
            "<h3>"+d.name+"</h3><table>"+
            row("Company",d.vendor)+
            row("Family / Model / Stepping",
                [d.family,d.model,d.stepping].filter(Boolean).join(" / "))+
            row("Cache",d.cache)+
            row("System",d.system+" ("+d.architecture+")")+
            row("Cores",d.physical_cores+" physical / "+d.total_cores+" total")+
            row("Speed now",d.frequency_mhz+" MHz")+
                        row("Speed range",d.max_frequency_mhz? (d.min_frequency_mhz||0)+" - "+d.max_frequency_mhz+" MHz":null)+
            row("Temperature",d.temperature? d.temperature+"°C":null)+
            row("Load (1/5/15 min)",d.load_average? d.load_average.join(" / "):null)+
            row("Running since",d.uptime+" ago")+
            row("RAM",d.ram_used_gb+" / "+d.ram_total_gb+" GB ("+d.ram_used_percent+"%)")+
            row("Swap",d.swap_total_gb+" GB ("+d.swap_used_percent+"% used)")+
            "</table><h4>Total CPU usage: "+d.usage+"%</h4>"+cores;
        plateMat.emissive.setRGB(d.usage/100*0.7,0,(1-d.usage/100)*0.35);
    }
    load(); setInterval(load,2000);
    </script></body></html>
    """

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
