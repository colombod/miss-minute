#include "network.hpp"
#include "mbedtls/gcm.h"
#include "mbedtls/md.h"
#include "mbedtls/platform_util.h"
#include "esp_crt_bundle.h"
#include "esp_http_client.h"
#include "esp_http_server.h"
#include "esp_netif_sntp.h"
#include "esp_random.h"
#include "esp_wifi.h"
#include "nvs_flash.h"
#include "nvs.h"
#include "esp_timer.h"
#include <atomic>
#include <string>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <cctype>

namespace net {
namespace {
struct Config {
    char ssid[33],pass[65],origin[121],token[161];
};
Config current={"","","https://miss-minute-agent.vercel.app",""};
Config pending{},previous{};
struct Network {char ssid[33],pass[65];};
Network saved[3]={};
unsigned indexNext=0;
int64_t started=0;
bool testing=false;
std::atomic<bool> badPassword{false},rolledBack{false},saveError{false};
std::string choices;
void remember(){
    Network next[3]{};
    strcpy(next[0].ssid,current.ssid);
    strcpy(next[0].pass,current.pass);
    int i=1;
    for(auto &item:saved)
        if(*item.ssid && strcmp(item.ssid,current.ssid) && i<3)next[i++]=item;
    memcpy(saved,next,sizeof(next));
    nvs_handle_t h;
    if(nvs_open("minute",NVS_READWRITE,&h)==ESP_OK){
        if(nvs_set_blob(h,"networks",saved,sizeof(saved))!=ESP_OK||nvs_commit(h)!=ESP_OK)saveError=true;
        nvs_close(h);
    }else saveError=true;
}
std::atomic<bool> connected{false},station{false},updated{false};
bool initialized=false,clockStarted=false;
std::atomic<int> retries{0};
httpd_handle_t server;
char nonce[33];
constexpr const char *path="/api/turn";
bool valid_origin(const char *s){
    constexpr char suffix[]=".vercel.app";
    size_t n=strlen(s);
    if(n<=8+strlen(suffix)||strncmp(s,"https://",8)||strcmp(s+n-strlen(suffix),suffix))return false;
    for(const char *c=s+8; c<s+n-strlen(suffix); ++c)
        if(!islower((unsigned char)*c)&&!isdigit((unsigned char)*c)&&*c!='-')return false;
    return true;
}
bool valid_token(const char *s){
    if(strncmp(s,"mma1.miss-minute.",17)||strlen(s)!=136||s[49]!='.')return false;
    for(int i=17;i<49;i++)if(!isxdigit((unsigned char)s[i]))return false;
    for(int i=50;i<136;i++)if(!isalnum((unsigned char)s[i])&&s[i]!='-'&&s[i]!='_')return false;
    return true;
}
bool store(const Config &next){
    nvs_handle_t h;
    if(nvs_open("minute",NVS_READWRITE,&h)!=ESP_OK)return false;
    bool ok=nvs_set_blob(h,"profile",&next,sizeof(next))==ESP_OK && nvs_commit(h)==ESP_OK;
    nvs_close(h);
    return ok;
}
void event(void*,esp_event_base_t base,int32_t id,void *data){
    if(base==IP_EVENT&&id==IP_EVENT_STA_GOT_IP&&station){
        badPassword=false;
        retries=0;connected=true;
        if(!clockStarted){
            esp_sntp_config_t c=ESP_NETIF_SNTP_DEFAULT_CONFIG("pool.ntp.org");
            clockStarted=esp_netif_sntp_init(&c)==ESP_OK;
        }
    }
    if(base==WIFI_EVENT&&id==WIFI_EVENT_STA_DISCONNECTED){
        connected=false;
        if(station.load()){
            int reason=static_cast<wifi_event_sta_disconnected_t*>(data)->reason;
            badPassword=reason==WIFI_REASON_AUTH_FAIL||reason==WIFI_REASON_4WAY_HANDSHAKE_TIMEOUT||
                        reason==WIFI_REASON_HANDSHAKE_TIMEOUT;
            ++retries;
            esp_wifi_connect();
        }
    }
}
bool connect(){
    if(!configured())return true;
    wifi_config_t c={};
    memcpy(c.sta.ssid,current.ssid,strlen(current.ssid));
    memcpy(c.sta.password,current.pass,strlen(current.pass));
    c.sta.threshold.authmode=WIFI_AUTH_WPA2_PSK;
    if(esp_wifi_set_mode(WIFI_MODE_STA)!=ESP_OK ||
       esp_wifi_set_config(WIFI_IF_STA,&c)!=ESP_OK ||esp_wifi_start()!=ESP_OK)return false;
    started=esp_timer_get_time();retries=0;badPassword=false;station=true;
    return esp_wifi_connect()==ESP_OK;
}
void stop_wifi(){
    station=false;
    connected=false;
    esp_wifi_stop();
}
int hex(char c){
    if(c>='0'&&c<='9')return c-'0';
    if(c>='A'&&c<='F')return c-'A'+10;
    if(c>='a'&&c<='f')return c-'a'+10;
    return -1;
}
bool decode(const char *value,char *dest,size_t cap){
    size_t n=0;
    while(*value){
        unsigned char c=*value++;
        if(c=='+')c=' ';
        else if(c=='%'){
            if(!value[0]||!value[1]||hex(value[0])<0||hex(value[1])<0)return false;
            c=16*hex(value[0])+hex(value[1]);value+=2;
        }
        if(c<32 || c==127 || n+1>=cap)return false;
        dest[n++]=c;
    }
    dest[n]=0;
    return true;
}
void headers(httpd_req_t*r){
    httpd_resp_set_hdr(r,"Cache-Control","no-store");
    httpd_resp_set_hdr(r,"Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'");
}
std::string escape(const char *s){
    std::string out;
    for(;*s;++s){
        switch(*s){
        case '&':out+="&amp;";break;
        case '<':out+="&lt;";break;
        case '>':out+="&gt;";break;
        case '"':out+="&quot;";break;
        case 39:out+="&#39;";break;
        default:if((unsigned char)*s>=32)out+=*s;
        }
    }
    return out;
}
void scan(){
    choices.clear();
    if(esp_wifi_set_mode(WIFI_MODE_STA)!=ESP_OK||esp_wifi_start()!=ESP_OK)return;
    wifi_scan_config_t cfg={};
    cfg.scan_time.active.max=115;
    wifi_ap_record_t ap[16]={};
    uint16_t count=16;
    if(esp_wifi_scan_start(&cfg,true)==ESP_OK&&esp_wifi_scan_get_ap_records(&count,ap)==ESP_OK){
        for(int i=0;i<count;i++){
            const char *name=(const char*)ap[i].ssid;
            if(!*name || (ap[i].authmode!=WIFI_AUTH_WPA2_PSK && ap[i].authmode!=WIFI_AUTH_WPA_WPA2_PSK &&
               ap[i].authmode!=WIFI_AUTH_WPA2_WPA3_PSK && ap[i].authmode!=WIFI_AUTH_WPA3_PSK))continue;
            std::string opt="<option value=\""+escape(name)+"\">";
            if(choices.find(opt)==std::string::npos)choices+=opt+escape(name)+"</option>";
        }
    }
    esp_wifi_stop();
}
esp_err_t page(httpd_req_t*r){
    headers(r);
    httpd_resp_set_type(r,"text/html; charset=utf-8");
    std::string html=R"html(<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>Miss Minute</title>
<style>body{background:#1d1916;color:#ffefcf;font:17px/1.35 system-ui;margin:4vw auto;padding:20px;max-width:400px}small,p{color:#eccf99}input,button,select{box-sizing:border-box;width:100%;display:block;font:inherit;padding:12px;border:0;border-radius:9px;margin:6px 0 16px;background:#fff2dc;color:#321b12}button{background:#ffad49;font-weight:bold;margin-top:24px}summary{cursor:pointer;padding:12px 0}h1{margin:0}</style>
<h1>Miss Minute</h1><p>Choose your 2.4 GHz Wi-Fi or phone hotspot. Stay connected to Miss-Minute until you save.</p>
<form method=post action="/save" autocomplete=off><input type=hidden name=nonce value=")html";
    html+=nonce;
    html+=R"html("><label>Nearby networks<select name=nearby><option value="">Select a network</option>)html";
    html+=choices;
    html+="</select></label>";
    if(*current.ssid)html+="<small>Last network &middot; "+escape(current.ssid)+"</small>";
    html+=R"html(<details><summary>Enter a network name manually</summary>
<label>Network name<input name=ssid maxlength=32 autocapitalize=none spellcheck=false></label></details>
<label>Wi-Fi password<input type=password name=pass maxlength=63 autocomplete=new-password placeholder="Leave blank for a saved network"></label>
<details><summary>Assistant &middot; )html";
    html+=*current.token?"paired":"token required";
    html+=R"html(</summary><label>Vercel address<input type=url required name=origin maxlength=120 value=")html";
    html+=current.origin;
    html+=R"html("></label><label>Assistant token<input type=password name=token maxlength=136 autocomplete=new-password placeholder="Keep existing pairing"></label>
<small>Only use a Miss Minute badge token. Changing servers requires a new token.</small></details>
<button>Connect badge</button><small>The badge will test the network and remember up to three. It will go back to your previous network if joining fails.</small></form>)html";
    return httpd_resp_send(r,html.c_str(),html.size());
}
esp_err_t save(httpd_req_t*r){
    headers(r);
    auto invalid=[&](){return httpd_resp_send_err(r,HTTPD_400_BAD_REQUEST,"Check the network, WPA2 password, HTTPS Vercel origin and assistant token.");};
    char form[1400]={};
    if(updated||!r->content_len||r->content_len>=sizeof(form))return invalid();
    unsigned got=0;
    while(got<r->content_len){
        int n=httpd_req_recv(r,form+got,r->content_len-got);
        if(n<=0)return invalid();
        got+=n;
    }
    Config next={};
    char check[33]={},nearby[33]={};
    char *ctx=nullptr;
    for(char *part=strtok_r(form,"&",&ctx);part;part=strtok_r(nullptr,"&",&ctx)){
        char *v=strchr(part,'=');
        if(!v)return invalid();
        *v++=0;
        if(!strcmp(part,"nonce")){if(!decode(v,check,sizeof(check)))return invalid();}
        else if(!strcmp(part,"nearby")){if(!decode(v,nearby,sizeof(nearby)))return invalid();}
        else if(!strcmp(part,"ssid")){if(!decode(v,next.ssid,sizeof(next.ssid)))return invalid();}
        else if(!strcmp(part,"pass")){if(!decode(v,next.pass,sizeof(next.pass)))return invalid();}
        else if(!strcmp(part,"origin")){if(!decode(v,next.origin,sizeof(next.origin)))return invalid();}
        else if(!strcmp(part,"token")){if(!decode(v,next.token,sizeof(next.token)))return invalid();}
    }
    if(!*next.ssid)strcpy(next.ssid,*nearby?nearby:current.ssid);
    for(auto &n:saved)if(!*next.pass&&!strcmp(n.ssid,next.ssid))strcpy(next.pass,n.pass);
    if(!*next.pass&&!strcmp(current.ssid,next.ssid))strcpy(next.pass,current.pass);
    if(!*next.token&&!strcmp(current.origin,next.origin))strcpy(next.token,current.token);
    if(strcmp(check,nonce)||!*next.ssid||strlen(next.pass)<8||strlen(next.pass)>63||
       !valid_origin(next.origin)||!valid_token(next.token))return invalid();
    pending=next;
    auto rc=httpd_resp_sendstr(r,"Joining Wi-Fi. You can close this page. Look for Wi-Fi connected on the badge. If it fails, swipe to Phone setup and try again.");
    updated=true;
    return rc;
}
}
const char *host(){return current.origin+8;}
const char *token(){
    return valid_origin(current.origin) && valid_token(current.token)?current.token:nullptr;
}
bool configured(){return current.ssid[0]&&current.token[0];}
bool joined(){return connected.load();}
int saved_state(){return testing?0:rolledBack||saveError?2:connected?1:0;}
bool ready(){return connected && time(nullptr)>1735689600;}
const char *state(){
    if(!initialized)return "Wi-Fi error";
    if(saveError)return "Storage error";
    if(rolledBack)return connected?"Previous Wi-Fi":"Join failed";
    if(!configured())return "Wi-Fi not set";
    if(badPassword)return "Check password";
    if(connected)return "Wi-Fi connected";
    if(station&&retries.load()<2)return "Joining Wi-Fi";
    return "Wi-Fi disconnected";
}
bool init(){
    if(nvs_flash_init()!=ESP_OK)return false;
    nvs_handle_t h;
    if(nvs_open("minute",NVS_READONLY,&h)==ESP_OK){
        Config data={};
        size_t n=sizeof(data);
        bool read=nvs_get_blob(h,"profile",&data,&n)==ESP_OK;
        size_t bytes=sizeof(saved);
        if(nvs_get_blob(h,"networks",saved,&bytes)!=ESP_OK||bytes!=sizeof(saved))memset(saved,0,sizeof(saved));
        for(auto &item:saved)if(item.ssid[32]||item.pass[64])item={};
        nvs_close(h);
        if(read && n==sizeof(data) && !data.origin[120]&&!data.ssid[32]&&!data.pass[64]&&!data.token[160]
           && valid_origin(data.origin)&&valid_token(data.token))current=data;
    }
    if(esp_netif_init()!=ESP_OK||esp_event_loop_create_default()!=ESP_OK)return false;
    if(!esp_netif_create_default_wifi_sta()||!esp_netif_create_default_wifi_ap())return false;
    wifi_init_config_t cfg=WIFI_INIT_CONFIG_DEFAULT();
    cfg.nvs_enable=0;
    if(esp_wifi_init(&cfg)!=ESP_OK||esp_wifi_set_storage(WIFI_STORAGE_RAM)!=ESP_OK)return false;
    if(esp_event_handler_register(WIFI_EVENT,WIFI_EVENT_STA_DISCONNECTED,event,nullptr)!=ESP_OK||
       esp_event_handler_register(IP_EVENT,IP_EVENT_STA_GOT_IP,event,nullptr)!=ESP_OK)return false;
    initialized=true;
    return connect();
}
// A paired USB host can set only the Wi-Fi network. The SSID must be
// visible on 2.4 GHz. Authenticate the badge before releasing a password.
static uint8_t challengeBytes[12];
static char requested[33];
static int64_t validUntil=0;
static bool derive(const uint8_t *data,size_t len,uint8_t *out){
    return mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256),
        (const uint8_t*)current.token,strlen(current.token),data,len,out)==0;
}
bool challenge(const char *ssid,uint8_t *proof){
    validUntil=0;
    if(server||testing||!token()||!*ssid||strlen(ssid)>32)return false;
    stop_wifi();
    bool found=false;
    if(esp_wifi_set_mode(WIFI_MODE_STA)==ESP_OK&&esp_wifi_start()==ESP_OK){
        wifi_scan_config_t cfg={};
        cfg.ssid=(uint8_t*)ssid;
        wifi_ap_record_t records[8]={};
        uint16_t n=8;
        if(esp_wifi_scan_start(&cfg,true)==ESP_OK && esp_wifi_scan_get_ap_records(&n,records)==ESP_OK){
            for(unsigned i=0;i<n;++i)
                if(!strcmp(ssid,(char*)records[i].ssid)&&records[i].authmode>=WIFI_AUTH_WPA2_PSK)found=true;
        }
        esp_fill_random(challengeBytes,sizeof(challengeBytes));
    }
    stop_wifi();
    connect();
    if(!found)return false;
    strcpy(requested,ssid);
    memcpy(proof,challengeBytes,12);
    validUntil=esp_timer_get_time()+120000000;
    return derive(challengeBytes,12,proof+12);
}
bool provision(const uint8_t *sealed){
    if(server||testing||!token()||esp_timer_get_time()>=validUntil)return false;
    validUntil=0;
    uint8_t key[32],pass[64]={};
    static const char context[]="miss-minute/usb-wifi/v1";
    if(!derive((const uint8_t*)context,strlen(context),key))return false;
    mbedtls_gcm_context g;
    mbedtls_gcm_init(&g);
    bool ok=mbedtls_gcm_setkey(&g,MBEDTLS_CIPHER_ID_AES,key,256)==0 &&
        mbedtls_gcm_auth_decrypt(&g,64,challengeBytes,12,(const uint8_t*)requested,strlen(requested),
            sealed+64,16,sealed,pass)==0 && !pass[63] && strlen((const char*)pass)>=8;
    mbedtls_gcm_free(&g);
    mbedtls_platform_zeroize(key,sizeof(key));
    if(ok){
        stop_wifi();
        previous=current;
        strcpy(current.ssid,requested);
        memcpy(current.pass,pass,sizeof(pass));
        testing=true;rolledBack=false;saveError=false;
        started=esp_timer_get_time();
        connect();
    }
    mbedtls_platform_zeroize(pass,sizeof(pass));
    return ok;
}
bool pair(const char *token){
    if(!initialized||!valid_token(token)||server||*current.token)return false;
    Config next=current;
    strcpy(next.token,token);
    if(!store(next))return false;
    current=next;
    return true;
}
bool start_setup(char *panel,unsigned len){
    if(!initialized||server)return false;
    validUntil=0;
    stop_wifi();
    updated=false;rolledBack=false;saveError=false;
    scan();
    wifi_config_t ap={};
    strcpy((char*)ap.ap.ssid,"Miss-Minute");
    ap.ap.max_connection=1;
    ap.ap.channel=6;ap.ap.authmode=WIFI_AUTH_WPA2_PSK;
    const char chars[]="ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    for(int i=0;i<12;i++)ap.ap.password[i]=chars[esp_random()%32];
    snprintf(nonce,sizeof(nonce),"%08lx%08lx%08lx%08lx",(unsigned long)esp_random(),(unsigned long)esp_random(),(unsigned long)esp_random(),(unsigned long)esp_random());
    if(esp_wifi_set_mode(WIFI_MODE_AP)!=ESP_OK||esp_wifi_set_config(WIFI_IF_AP,&ap)!=ESP_OK||esp_wifi_start()!=ESP_OK)return false;
    httpd_config_t cfg=HTTPD_DEFAULT_CONFIG();
    cfg.stack_size=10240;
    if(httpd_start(&server,&cfg)!=ESP_OK)return false;
    httpd_uri_t home={}; home.uri="/";home.method=HTTP_GET;home.handler=page;
    httpd_uri_t post={}; post.uri="/save";post.method=HTTP_POST;post.handler=save;
    if(httpd_register_uri_handler(server,&home)!=ESP_OK||httpd_register_uri_handler(server,&post)!=ESP_OK)return false;
    snprintf(panel,len,"%s",ap.ap.password);
    return true;
}
bool has_update(){return updated;}
void stop_setup(){
    if(server){httpd_stop(server);server=nullptr;}
    stop_wifi();
    if(updated){
        if(!testing)previous=current;
        current=pending;
        testing=true;
        started=esp_timer_get_time();
    }
    updated=false;
    connect();
}
bool network_name(char *name,unsigned len){
    wifi_ap_record_t ap{};
    if(esp_wifi_sta_get_ap_info(&ap)!=ESP_OK)return false;
    snprintf(name,len,"%.20s",ap.ssid);
    return true;
}
void poll(){
    if(server||!initialized)return;
    if(connected){
        if(testing){
            if(store(current))remember();
            else saveError=true;
            previous={};pending={};testing=false;
        }
        started=esp_timer_get_time();
        return;
    }
    if(!configured()||esp_timer_get_time()-started<18000000)return;
    if(testing){
        stop_wifi();
        current=previous;previous={};pending={};
        testing=false;rolledBack=true;
        connect();
        return;
    }
    started=esp_timer_get_time();
    for(unsigned i=0;i<3;i++){
        auto &other=saved[indexNext++%3];
        if(!*other.ssid || !strcmp(other.ssid,current.ssid))continue;
        stop_wifi();
        strcpy(current.ssid,other.ssid);
        strcpy(current.pass,other.pass);
        connect();
        break;
    }
}
int turn(int16_t *audio,unsigned samples,unsigned capacity){
    if(!ready())return -1;
    char url[150],auth[180];
    snprintf(url,sizeof(url),"%s%s",current.origin,path);
    snprintf(auth,sizeof(auth),"Bearer %s",current.token);
    esp_http_client_config_t cfg={};
    cfg.url=url;cfg.crt_bundle_attach=esp_crt_bundle_attach;
    cfg.method=HTTP_METHOD_POST;cfg.timeout_ms=45000;
    bool binary=false;
    cfg.user_data=&binary;
    cfg.event_handler=[](esp_http_client_event_t *e)->esp_err_t{
        if(e->event_id==HTTP_EVENT_ON_HEADER && e->header_key && e->header_value &&
           !strcasecmp(e->header_key,"Content-Type"))
            *static_cast<bool*>(e->user_data)=!strncasecmp(e->header_value,"application/octet-stream",24);
        return ESP_OK;
    };
    cfg.disable_auto_redirect=true;
    auto client=esp_http_client_init(&cfg);
    if(!client)return -2;
    auto finish=[&](int result){esp_http_client_close(client);esp_http_client_cleanup(client);return result;};
    esp_http_client_set_header(client,"Authorization",auth);
    esp_http_client_set_header(client,"Content-Type","application/octet-stream");
    if(esp_http_client_open(client,2*samples)!=ESP_OK)return finish(-2);
    char *buf=(char*)audio;
    for(unsigned sent=0;sent<2*samples;){
        int n=esp_http_client_write(client,buf+sent,2*samples-sent);
        if(n<=0)return finish(-2);
        sent+=n;
    }
    auto size=esp_http_client_fetch_headers(client);
    int status=esp_http_client_get_status_code(client);
    if(status!=200)return finish(status>0?-status:-2);
    if(!binary || size<0 || size>capacity*2)return finish(-3);
    int total=0;
    while(total<int(capacity*2)){
        int n=esp_http_client_read(client,buf+total,capacity*2-total);
        if(n<0)return finish(-3);
        if(!n)break;
        total+=n;
    }
    if(!total||total%2||!esp_http_client_is_complete_data_received(client))return finish(-3);
    return finish(total/2);
}
}
