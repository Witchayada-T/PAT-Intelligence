/* This dashboard is available only on the local listener. */
window.PATReady=(async()=>{
  try{
    const response=await fetch('/api/auth/status');
    if(!response.ok)throw Error('status unavailable');
    const data=await response.json();
	const infoResponse=await fetch('/api/app-info');
	const info=infoResponse.ok?await infoResponse.json():{};
    window.PATAuthenticated=true;
    window.PATRole='reviewer';
    window.PATCanReview=true;
    window.PATUsername=data.user?.username||'ผู้ตรวจทานในเครื่อง';
    window.PATDemoMode=data.local_mode;
    document.getElementById('signed-in').textContent='โหมดผู้ตรวจทานในเครื่อง · ไม่ต้องตั้งค่าบัญชีหรือเข้าสู่ระบบ';
	document.getElementById('app-version').textContent=info.version?'เวอร์ชัน '+info.version:'';
    window.PATWebsite=data.local_mode===false;
    if (window.PATWebsite) {
      const status=document.getElementById('signed-in');
      status.textContent='เครื่องมือจัดการเว็บไซต์ในเครื่อง';
      if(data.public_url){
        const link=document.createElement('a');
        link.href=data.public_url;
        link.textContent='เปิดคลังข่าวสาธารณะ';
        link.target='_blank';
        link.rel='noopener';
        status.append(' · ',link);
      }
      document.getElementById('mode-notice').textContent='ข่าวที่รวบรวมและเอกสารที่นำเข้าจะไม่เผยแพร่โดยอัตโนมัติ';
      document.getElementById('shutdown').remove();
    }
    document.getElementById('app-shell').hidden=false;
  }catch{
    document.getElementById('connection-error').hidden=false;
  }
})();
