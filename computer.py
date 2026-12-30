from flask import Flask, jsonify
import psutil, platform, os

app = Flask(__name__)

@app.route("/api/cpu")
def cpu_info():
    freq = psutil.cpu_freq()
    temp = None
    try:
        temps = psutil.sensors_temperatures()
        if temps:
            temp = list(temps.values())[0][0].current
    except Exception:
        pass
    return jsonify({
        "name": platform.processor() or platform.machine(),
        "system": platform.system() + " " + platform.release(),
        "architecture": platform.machine(),
        "physical_cores": psutil.cpu_count(logical=False),
        "total_cores": psutil.cpu_count(logical=True),
        "usage": psutil.cpu_percent(interval=0.3),
        "per_core": psutil.cpu_percent(interval=0.3, percpu=True),
        "frequency_mhz": round(freq.current) if freq else None,
        "max_frequency_mhz": round(freq.max) if freq else None,
        "temperature": temp,
        "ram_total_gb": round(psutil.virtual_memory().total / 1e9, 1),
        "ram_used_percent": psutil.virtual_memory().percent,
        "boot_time": psutil.boot_time(),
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
          padding:20px;width:340px;text-align:left}
    .bar{background:#333;border-radius:10px;height:16px;overflow:hidden;margin:4px 0 10px}
    .fill{background:linear-gradient(90deg,#9d4edd,#ff1493);height:100%;transition:width .5s}
    #model{width:360px;height:360px;cursor:grab}
    </style></head><body>
    <h1>🖥️ My CPU</h1>
    <div class='wrap'>
        <div class='card' id='info'>Loading...</div>
        <div>
            <div id='model'></div>
            <p>Drag the chip to rotate it 👆</p>
        </div>
    </div>

    <script src='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js'></script>
    <script>
    // ---- 3D CPU model ----
    let scene = new THREE.Scene();
    let camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
    camera.position.set(4, 4, 6); camera.lookAt(0, 0, 0);
    let renderer = new THREE.WebGLRenderer({alpha: true, antialias: true});
    renderer.setSize(360, 360);
    document.getElementById('model').appendChild(renderer.domElement);

    scene.add(new THREE.AmbientLight(0xffffff, 0.7));
    let light = new THREE.PointLight(0x9d4edd, 1.5);
    light.position.set(5, 5, 5); scene.add(light);

    let cpu = new THREE.Group();
    // green board
    let board = new THREE.Mesh(
        new THREE.BoxGeometry(3.4, 0.15, 3.4),
        new THREE.MeshStandardMaterial({color: 0x0b6e2f}));
    cpu.add(board);
    // silver chip top (this glows with usage)
    let chipMat = new THREE.MeshStandardMaterial(
        {color: 0xc0c0c0, metalness: 0.9, roughness: 0.25,
         emissive: 0x330066});
    let chip = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.35, 2.2), chipMat);
    chip.position.y = 0.25; cpu.add(chip);
    // gold pins around the chip
    let pinMat = new THREE.MeshStandardMaterial({color: 0xffd700, metalness: 1});
    for (let i = -5; i <= 5; i++) {
        for (let side of [-1, 1]) {
            let p1 = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.1, 0.35), pinMat);
            p1.position.set(i * 0.28, 0.1, side * 1.45); cpu.add(p1);
            let p2 = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.1, 0.12), pinMat);
            p2.position.set(side * 1.45, 0.1, i * 0.28); cpu.add(p2);
        }
    }
    scene.add(cpu);

    let dragging = false, lastX = 0, lastY = 0;
    renderer.domElement.addEventListener('pointerdown', e => {
        dragging = true; lastX = e.clientX; lastY = e.clientY; });
    window.addEventListener('pointerup', () => dragging = false);
    window.addEventListener('pointermove', e => {
        if (!dragging) return;
        cpu.rotation.y += (e.clientX - lastX) * 0.01;
        cpu.rotation.x += (e.clientY - lastY) * 0.01;
        lastX = e.clientX; lastY = e.clientY;
    });

    function animate() {
        requestAnimationFrame(animate);
        if (!dragging) cpu.rotation.y += 0.01;
        renderer.render(scene, camera);
    }
    animate();

    // ---- live CPU data ----
    async function load() {
        let d = await (await fetch('/api/cpu')).json();
        let cores = d.per_core.map((u, i) =>
            "Core " + (i + 1) + ": " + u + "%" +
            "<div class='bar'><div class='fill' style='width:" + u + "%'></div></div>"
        ).join("");
        document.getElementById('info').innerHTML =
            "<h3>" + d.name + "</h3>" +
            "<p>System: " + d.system + " (" + d.architecture + ")</p>" +
            "<p>Cores: " + d.physical_cores + " physical / " + d.total_cores + " total</p>" +
            "<p>Speed: " + d.frequency_mhz + " MHz (max " + d.max_frequency_mhz + " MHz)</p>" +
            (d.temperature ? "<p>Temperature: " + d.temperature + "°C</p>" : "") +
            "<p>RAM: " + d.ram_total_gb + " GB, " + d.ram_used_percent + "% used</p>" +
            "<h4>Total CPU usage: " + d.usage + "%</h4>" + cores;
        // chip glows purple at low usage, red at high usage
        chipMat.emissive.setRGB(d.usage / 100, 0, 1 - d.usage / 100);
    }
    load(); setInterval(load, 2000);
    </script></body></html>
    """

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))