/* Authentication and first-time setup for the local Windows application. */
const loginForm=document.getElementById('login-form');
const setupForm=document.getElementById('setup-form');
const setupPanel=document.getElementById('first-setup');

loginForm.onsubmit=async event=>{
  event.preventDefault();
  const button=loginForm.querySelector('button');
  button.disabled=true;
  document.getElementById('login-error').textContent='';
  try{
    const response=await fetch('/api/auth/login',{
      method:'POST',
      headers:{'X-PAT-Request':'local','Content-Type':'application/json'},
      body:JSON.stringify({
        username:document.getElementById('login-user').value,
        password:document.getElementById('login-password').value
      })
    });
    if(!response.ok)throw Error('เข้าสู่ระบบไม่สำเร็จ ตรวจชื่อ รหัสผ่าน หรือรอแล้วลองอีกครั้ง');
    document.getElementById('login-password').value='';
    location.reload();
  }catch(error){
    document.getElementById('login-error').textContent=error.message;
  }finally{
    button.disabled=false;
  }
};

window.PATReady=(async()=>{
  try{
    const response=await fetch('/api/auth/status');
    const data=await response.json();
    window.PATAuthenticated=data.authenticated;
    if(!data.authenticated){
      document.getElementById('login-screen').hidden=false;
      const firstSetup=data.setup_needed&&data.setup_available;
      loginForm.hidden=firstSetup;
      setupPanel.hidden=!firstSetup;
      document.getElementById('local-setup-hint').textContent=firstSetup
        ?'ตั้งค่าผู้ดูแลครั้งแรกในหน้านี้ แล้วโปรแกรมจะเข้าสู่ระบบให้ทันที'
        :'เข้าสู่ระบบด้วยบัญชีที่ผู้ดูแลสร้างให้';
      return;
    }
    window.PATRole=data.user.role;
    window.PATUsername=data.user.username;
    document.getElementById('signed-in').textContent=data.user.username+' · '+(data.user.role==='admin'?'ผู้ดูแล':'ผู้ใช้งาน')+(data.demo?' · สาธิตในเครื่อง':'');
    if(data.user.role!=='admin'){
      for(const view of ['settings','accounts','support','archive','analysis','reports'])document.querySelector('[data-view="'+view+'"]').hidden=true;
      document.getElementById('collect').hidden=true;
      for(const button of document.querySelectorAll('[data-admin-only]'))button.hidden=true;
    }
    document.getElementById('app-shell').hidden=false;
  }catch{
    document.getElementById('login-screen').hidden=false;
    document.getElementById('login-error').textContent='เชื่อมต่อโปรแกรม PAT ไม่ได้';
  }
})();

setupForm.onsubmit=async event=>{
  event.preventDefault();
  const error=document.getElementById('setup-error');
  const password=document.getElementById('setup-password').value;
  error.textContent='';
  if(password!==document.getElementById('setup-confirm').value){
    error.textContent='รหัสผ่านยืนยันไม่ตรงกัน';
    return;
  }
  const button=setupForm.querySelector('button');
  button.disabled=true;
  try{
    const response=await fetch('/api/auth/setup',{
      method:'POST',
      headers:{'X-PAT-Request':'local','Content-Type':'application/json'},
      body:JSON.stringify({
        username:document.getElementById('setup-user').value,
        password
      })
    });
    if(!response.ok)throw Error('สร้างผู้ดูแลไม่สำเร็จ ตรวจชื่อและรหัสผ่าน หรืออาจมีผู้ดูแลแล้ว');
    document.getElementById('setup-password').value='';
    document.getElementById('setup-confirm').value='';
    location.reload();
  }catch(problem){
    error.textContent=problem.message;
  }finally{
    button.disabled=false;
  }
};
