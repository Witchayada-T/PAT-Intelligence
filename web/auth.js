/* Local Windows mode opens directly without administrator setup or sign-in. */
window.PATReady=(async()=>{
  try{
    const response=await fetch('/api/auth/status');
    if(!response.ok)throw Error('status unavailable');
    const data=await response.json();
    window.PATAuthenticated=true;
    window.PATRole='admin';
    window.PATUsername=data.user?.username||'ผู้ตรวจทานในเครื่อง';
    window.PATDemoMode=true;
    document.getElementById('signed-in').textContent='โหมดผู้ตรวจทานในเครื่อง · ไม่ต้องตั้งค่าบัญชีหรือเข้าสู่ระบบ';
    document.getElementById('app-shell').hidden=false;
  }catch{
    document.getElementById('connection-error').hidden=false;
  }
})();
