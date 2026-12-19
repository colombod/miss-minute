from pathlib import Path
import re,sys
b=Path(__file__).parent
host=sys.argv[1]
assert host=='staging.invalid' or re.fullmatch('miss-minute-agent-[a-z0-9]+-wintermute-team[.]vercel[.]app',host)
src=b.parent/'live-qualified/meter/main'
def patch(name,changes):
 s=(src/name).read_text()
 for old,new in changes:
  assert s.count(old)==1,old
  s=s.replace(old,new)
 (b/'meter/main'/name).write_text(s)
patch('gateway.hpp',[
 ('class Gateway {','''// Single-use test image. Pin only the host, never the temporary authorization.
static char stageHeader[3072]{};
static constexpr char stageHost[]="'''+host+'''";
class Gateway {'''),
 ('        if(esp_transport_ws_set_auth(ws,auth)!=ESP_OK ||','''        static char staged[3456];
        if(lab){
            if(!stageHeader[0])return "No stage credentials";
            snprintf(staged,sizeof(staged),"%s%s\\r\\n",check?"X-Minute-Check: 1\\r\\n":headers,stageHeader);
        }
        if(esp_transport_ws_set_auth(ws,auth)!=ESP_OK ||'''),
 ('esp_transport_ws_set_headers(ws,check?', 'esp_transport_ws_set_headers(ws,lab?staged:check?'),
 ('esp_transport_connect(ws,net::host(),443,11000)', 'esp_transport_connect(ws,lab?stageHost:net::host(),443,11000)')])
patch('main.cpp',[
 ('                static bool spent=false;', '''                static bool spent=false,verified=false;
                if(!strcmp(cmd,"STAGE")&&!spent){
                    verified=false;
                    if(!line(stageHeader,sizeof(stageHeader),3000))stageHeader[0]=0;
                    if(strncmp(stageHeader,"Cookie: ",8)&&strncmp(stageHeader,"x-vercel-trusted-oidc-idp-token: ",33))
                        stageHeader[0]=0;
                    if(stageHeader[0]&&net::ready()&&!busy.exchange(true)){
                        {Gateway probe;verified=!probe.open(true,true);}
                        busy=false;
                    }
                    message("MMA1 STAGE %u\\n",unsigned(verified));continue;
                }'''),
 ('id==boot&&!spent&&net::ready()', 'id==boot&&verified&&!spent&&net::ready()'),
 ('                    metering=false;', '                    memset(stageHeader,0,sizeof(stageHeader));metering=false;')])
