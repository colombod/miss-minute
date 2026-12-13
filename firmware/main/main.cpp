#include "bsp/esp-bsp.h"
#include "bsp_board_extra.h"
#include "driver/usb_serial_jtag.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_rom_crc.h"
#include "esp_timer.h"
#include "face.hpp"
#include "network.hpp"
#include "gateway.hpp"
#include "nvs.h"
#include <cmath>
#include <algorithm>
#include <atomic>
#include <cstdio>
#include <cstring>

namespace {
using minute::Mood;
constexpr unsigned rate=24000, max_record=12*rate, max_reply=24*rate;
constexpr int block=480;
std::atomic<Mood> mood{Mood::Idle};
std::atomic<int> level{0}, progress{0};
std::atomic<bool> held{false}, busy{false};
std::atomic<const char*> caption{"Starting"};
TaskHandle_t worker;
lv_obj_t *canvas,*label,*title,*hint,*panel,*detail,*qr,*stepTitle,*stepHelp;
std::atomic<int> setupStep{0};
enum class Page { Voice, Settings, Phone };
enum class Action { None, Talk, Phone, Close, Test, Quieter, Louder };
std::atomic<Page> page{Page::Voice};
std::atomic<Action> action{Action::None};
std::atomic<bool> interrupt{false},inLive{false},endLive{false};
std::atomic<const char*> gatewayState{"Voice idle"};
std::atomic<bool> liveArmed{false},wifiLive{true};
bool useGateway(){return wifiLive && net::configured() && net::token() && !liveArmed;}
const char *idleCaption(){
    return liveArmed?"Hold for USB":useGateway()?"Hold for live":!net::configured()?"Swipe for settings":"Hold to talk";
}
char instructions[180];
std::atomic<int> volume{80};
void load_volume(){
    nvs_handle_t config;
    if(nvs_open("minute",NVS_READONLY,&config)!=ESP_OK)return;
    uint8_t value=0;
    if(nvs_get_u8(config,"volume",&value)==ESP_OK && value>=5 && value<=100)volume=value;
    nvs_close(config);
}
bool adjust_volume(int delta){
    const int old=volume.load(), next=std::clamp(old+delta,5,100);
    if(old==next)return true;
    if(bsp_extra_codec_volume_set(next,nullptr)!=ESP_OK)return false;
    nvs_handle_t config;
    if(nvs_open("minute",NVS_READWRITE,&config)==ESP_OK){
        bool saved=nvs_set_u8(config,"volume",next)==ESP_OK && nvs_commit(config)==ESP_OK;
        nvs_close(config);
        if(saved){volume=next;return true;}
    }
    bsp_extra_codec_volume_set(old,nullptr);
    return false;
}
unsigned setupStart;
void trigger(Action next){
    if(busy.exchange(true))return;
    action=next;
    xTaskNotifyGive(worker);
}
uint16_t *pixels;
int16_t *pcm;
unsigned boot;
unsigned now(){return unsigned(esp_timer_get_time()/1000);}
void show(Mood m,const char *s){mood=m;caption=s;level=0;progress=0;}
void redraw(lv_timer_t*){
    Page mode=page.load();
    const char *status=net::state();
    if(strcmp(lv_label_get_text(hint),status)){
        lv_label_set_text(hint,status);
        lv_obj_set_style_text_color(hint,lv_color_hex(net::joined()?0x72e2bf:0xffaf47),0);
    }
    static int displayed=0;
    if(mode==Page::Phone){
        int next=setupStep.load();
        if(next==displayed)return;
        displayed=next;
        for(auto *w:{label,title,hint,detail,panel})lv_obj_add_flag(w,LV_OBJ_FLAG_HIDDEN);
        for(auto *w:{qr,stepTitle,stepHelp})lv_obj_remove_flag(w,LV_OBJ_FLAG_HIDDEN);
        std::fill(pixels,pixels+360*360,uint16_t(0x1881));
        lv_obj_invalidate(canvas);
        char data[100],help[100];
        bool join=next==1;
        if(join){
            snprintf(data,sizeof(data),"WIFI:T:WPA;S:Miss-Minute;P:%.12s;;",instructions);
            snprintf(help,sizeof(help),"%.12s\nTap for step 2",instructions);
        }else{
            strcpy(data,"http://192.168.4.1/");
            strcpy(help,"192.168.4.1\nTap to close");
        }
        lv_label_set_text(stepTitle,join?"1  Join Miss-Minute":"2  Open setup");
        lv_label_set_text(stepHelp,help);
        lv_qrcode_update(qr,data,strlen(data));
        return;
    }
    displayed=0;
    for(auto *w:{qr,stepTitle,stepHelp})lv_obj_add_flag(w,LV_OBJ_FLAG_HIDDEN);
    if(mode==Page::Settings){
        for(auto *w:{label,title,detail})lv_obj_add_flag(w,LV_OBJ_FLAG_HIDDEN);
        lv_obj_remove_flag(hint,LV_OBJ_FLAG_HIDDEN);
        lv_obj_align(hint,LV_ALIGN_CENTER,0,-90);
        lv_obj_remove_flag(panel,LV_OBJ_FLAG_HIDDEN);
        char menu[128];
        const char *modeLabel=liveArmed?"USB LIVE":!net::configured()?"SETTINGS":wifiLive?"WI-FI LIVE":"PUSH TO TALK";
        snprintf(menu,sizeof(menu),"%s\n \n-    Volume %d    +\n\nTest speaker\n\nPhone setup\n\nBack",modeLabel,volume.load());
        const char *text=menu;
        if(strcmp(text,lv_label_get_text(panel)))lv_label_set_text(panel,text);
        std::fill(pixels,pixels+360*360,uint16_t(0x1881));
        lv_obj_invalidate(canvas);
        return;
    }
    lv_obj_add_flag(panel,LV_OBJ_FLAG_HIDDEN);
    for(auto *w:{label,title,hint,detail})lv_obj_remove_flag(w,LV_OBJ_FLAG_HIDDEN);
    lv_obj_align(hint,LV_ALIGN_CENTER,0,-84);
    const char *extra=liveArmed?"USB voice":!net::configured()?"Phone setup":!net::joined()?"Check settings":
        !net::ready()?"Syncing clock":useGateway()?gatewayState.load():"Push to talk";
    char ssid[40]={};
    if(net::joined() && !busy && !liveArmed && useGateway() &&
       !strcmp(extra,"Voice idle") && net::network_name(ssid,sizeof(ssid)))extra=ssid;
    if(strcmp(lv_label_get_text(detail),extra))lv_label_set_text(detail,extra);
    minute::draw(pixels,{mood.load(),now(),level.load(),progress.load()});
    lv_obj_invalidate(canvas);
    const char *s=!busy && mood==Mood::Idle?idleCaption():caption.load();
    if(strcmp(lv_label_get_text(label),s)!=0)lv_label_set_text(label,s);
}
void touch(lv_event_t *e){
    auto code=lv_event_get_code(e);
    if(code!=LV_EVENT_PRESSED && code!=LV_EVENT_PRESSING && code!=LV_EVENT_RELEASED && code!=LV_EVENT_PRESS_LOST)return;
    static lv_point_t first;
    static unsigned when;
    static bool tracking=false;
    lv_point_t pt={};
    auto input=lv_indev_active();
    if(input)lv_indev_get_point(input,&pt);
    if(code==LV_EVENT_RELEASED||code==LV_EVENT_PRESS_LOST){
        held=false;tracking=false;
        return;
    }
    if(code==LV_EVENT_PRESSED){
        if(inLive){
            tracking=false;
            if(mood.load()==Mood::Speak)interrupt=true;
            else endLive=true;
            return;
        }
        if(mood.load()==Mood::Speak){interrupt=true;tracking=true;first=pt;when=now();return;}
        if(busy)return;
        if(page==Page::Phone){if(setupStep==1)setupStep=2;else trigger(Action::Close);return;}
        if(page==Page::Settings){
            if(pt.y<90){
                if(!liveArmed&&net::configured()&&net::token()){
                    wifiLive=!wifiLive.load();caption=idleCaption();
                }
                return;
            }
            if(pt.y<150)trigger(pt.x<180?Action::Quieter:Action::Louder);
            else if(pt.y<210)trigger(Action::Test);
            else if(pt.y<270)trigger(Action::Phone);
            else page=Page::Voice;
            return;
        }
        tracking=true;first=pt;when=now();
    }
    if(!tracking||busy)return;
    if(std::abs(pt.x-first.x)>48 || std::abs(pt.y-first.y)>48){
        tracking=false;page=Page::Settings;return;
    }
    if(now()-when>=320){
        tracking=false;held=true;trigger(Action::Talk);
    }
}
int envelope(int16_t *buf,int n){
    int sum=0;
    for(int i=0;i<n;++i)sum+=std::abs(int(buf[i]));
    return std::min(100,(sum/n)/34);
}
bool sendBytes(const void *src,size_t bytes){
    const auto *p=static_cast<const uint8_t*>(src);
    while(bytes){
        const int n=usb_serial_jtag_write_bytes(p,std::min(bytes,size_t(4096)),pdMS_TO_TICKS(700));
        if(n<=0)return false;
        p+=n;bytes-=n;
    }
    return true;
}
bool message(const char *fmt,unsigned a=0,unsigned b=0,unsigned c=0){
    char line[96];
    const int len=snprintf(line,sizeof(line),fmt,a,b,c);
    return len>0 && len<int(sizeof(line)) && sendBytes(line,len);
}
bool readExact(void *dest,unsigned len,unsigned timeout){
    auto p=static_cast<uint8_t*>(dest);
    unsigned start=now();
    while(len && now()-start<timeout){
        int n=usb_serial_jtag_read_bytes(p,len,pdMS_TO_TICKS(25));
        if(n<0)return false;
        len-=n;p+=n;
    }
    return len==0;
}
bool line(char *buf,unsigned capacity,unsigned timeout){
    unsigned n=0, start=now();
    while(n+1<capacity && now()-start<timeout){
        char c;
        if(!readExact(&c,1,30))continue;
        if(c=='\n'){buf[n]=0;return true;}
        if(c!='\r')buf[n++]=c;
    }
    return false;
}
unsigned crc(unsigned bytes){
    return esp_rom_crc32_le(0,reinterpret_cast<uint8_t*>(pcm),bytes);
}
int exchange(unsigned samples){
    unsigned id=esp_random(), echoed=0, bytes=2*samples, expected=0;
    char cmd[96];
    if(samples){
        if(!message("MMA1 REC %08x %u %08x\n",id,bytes,crc(bytes)))return 0;
        if(!line(cmd,sizeof(cmd),3000) || sscanf(cmd,"GET %x",&echoed)!=1 || echoed!=id)return 0;
        if(!sendBytes(pcm,bytes))return 0;
    }else if(!message("MMA1 TEST %08x\n",id))return 0;
    if(!line(cmd,sizeof(cmd),48000))return 0;
    if(!strncmp(cmd,"FAIL ",5))return -2;
    if(sscanf(cmd,"PLAY %x %u %x",&echoed,&bytes,&expected)!=3 ||
       echoed!=id || bytes==0 || bytes>max_reply*2 || bytes%2)return 0;
    for(unsigned offset=0;offset<bytes;offset+=4096){
        unsigned n=std::min(4096u,bytes-offset);
        if(!message("MMA1 NEXT %08x %u\n",id,offset) ||
           !readExact(reinterpret_cast<uint8_t*>(pcm)+offset,n,2000))return 0;
    }
    return crc(bytes)==expected?bytes/2:0;
}
unsigned record(){
    message("MMA1 TOUCH %08x\n",boot);
    esp_err_t rc=bsp_audio_voice_open(rate,true);
    if(rc!=ESP_OK){message("MMA1 MIC_OPEN %08x\n",unsigned(rc));return 0;}
    show(Mood::Listen,"Listening");
    const auto start=now();
    int16_t stereo[block*2];
    unsigned frames=0;
    // Ignore the DMA ring from before the press, including the partially filled descriptor.
    unsigned discard=BSP_AUDIO_DMA_DESCRIPTORS*BSP_AUDIO_DMA_FRAMES+BSP_AUDIO_DMA_FRAMES;
    while(held && frames<max_record && now()-start<12000){
        size_t got=0;
        const size_t want=std::min(sizeof(stereo),size_t(max_record-frames)*4);
        if(bsp_audio_voice_read(stereo,want,&got,300)!=ESP_OK || got==0 || got%4){
            message("MMA1 MIC_READ %u\n",unsigned(got));frames=0;break;
        }
        if(!held)break;
        unsigned n=got/4;
        if(discard){
            discard-=std::min(discard,n);
            continue;
        }
        for(unsigned i=0;i<n;++i)pcm[frames+i]=(int(stereo[2*i])+stereo[2*i+1])/2;
        level=envelope(pcm+frames,n);
        frames+=n;
        progress=100*frames/max_record;
    }
    if(bsp_audio_voice_close()!=ESP_OK)return 0;
    message("MMA1 CAPTURE %u %u\n",frames,now()-start);
    return frames;
}
bool play(unsigned n){
    if(bsp_audio_voice_open(rate,false)!=ESP_OK)return false;
    if(bsp_audio_voice_mute(false)!=ESP_OK){bsp_audio_voice_close();return false;}
    vTaskDelay(pdMS_TO_TICKS(40));
    message("MMA1 PLAYBACK %u\n",n);
    interrupt=false;
    show(Mood::Speak,"Tap to stop");
    int16_t stereo[block*2];
    bool good=true;
    for(unsigned i=0;i<n&&!interrupt;i+=block){
        unsigned count=std::min(unsigned(block),n-i);
        for(unsigned k=0;k<count;k++)stereo[k*2]=stereo[k*2+1]=pcm[i+k];
        level=envelope(pcm+i,count);
        size_t wrote=0;
        if(bsp_audio_voice_write(stereo,count*4,&wrote,500)!=ESP_OK || wrote!=count*4){good=false;break;}
    }
    if(!interrupt)vTaskDelay(pdMS_TO_TICKS(90));
    bsp_audio_voice_mute(true);
    return bsp_audio_voice_close()==ESP_OK && good;
}
#include "live.inc"
void voice(void*){
    for(;;){
        show(Mood::Idle,idleCaption());
        busy=false;
        while(!ulTaskNotifyTake(pdTRUE,pdMS_TO_TICKS(80))){
            net::poll();
            if(page==Page::Phone && (net::has_update()||now()-setupStart>300000)){
                if(!busy.exchange(true)){action=Action::Close;break;}
            }
            char first;
            if(usb_serial_jtag_read_bytes(&first,1,0)==1 && first=='P'){
                char cmd[170];
                if(!line(cmd,sizeof(cmd),500))continue;
                if(!strncmp(cmd,"JOIN ",5) && page==Page::Voice && !busy.exchange(true)){
                    uint8_t proof[44];
                    if(net::challenge(cmd+5,proof)){
                        message("MMA1 PROOF\n");
                        sendBytes(proof,sizeof(proof));
                    }else message("MMA1 UNAVAILABLE\n");
                    busy=false;
                    continue;
                }
                if(!strcmp(cmd,"WIFI") && page==Page::Voice && !busy.exchange(true)){
                    uint8_t sealed[80];
                    bool ok=readExact(sealed,sizeof(sealed),900)&&net::provision(sealed);
                    message("MMA1 WIFI %u\n",unsigned(ok));
                    if(ok)wifiLive=true;
                    busy=false;
                    continue;
                }
                if(!strcmp(cmd,"SAVED"))message("MMA1 SAVED %u\n",unsigned(net::saved_state()));
                if(!strncmp(cmd,"AIR ",4)){
                    message("MMA1 PAIRED %u\n",unsigned(net::pair(cmd+4)));
                    memset(cmd,0,sizeof(cmd));
                }
                if(strcmp(cmd,"ING")==0)message("MMA1 READY %08x 1\n",boot);
                if(strcmp(cmd,"STATUS")==0)message("MMA1 STATUS %u %u %u\n",unsigned(net::token()!=nullptr),unsigned(net::joined()),page==Page::Phone?unsigned(setupStep.load()):0);
                if(strcmp(cmd,"NET")==0)message("MMA1 NET %u %u %u\n",unsigned(net::configured()),unsigned(net::ready()),unsigned(useGateway()));
                if(strcmp(cmd,"CHECK")==0 && page==Page::Voice && !busy.exchange(true)){
                    // Verify the exact TLS and duplex path using silence only.
                    Gateway test;
                    auto problem=test.open(true);
                    unsigned count=0;uint8_t out[961];int16_t zeros[480]={};
                    if(!problem){
                        unsigned start=now();
                        for(;count<100;++count){
                            if(!test.frame(false,zeros,out)||out[0]!=0)break;
                            unsigned due=(count+1)*20,elapsed=now()-start;
                            if(due>elapsed)vTaskDelay(pdMS_TO_TICKS(due-elapsed));
                        }
                    }
                    message("MMA1 CHECK %u %u\n",count,unsigned(net::ready()));
                    busy=false;
                }
                if(strcmp(cmd,"VOL")==0)message("MMA1 VOLUME %u\n",unsigned(volume.load()));
                if(strcmp(cmd,"LIVE")==0 || strcmp(cmd,"BATCH")==0){
                    liveArmed=strcmp(cmd,"LIVE")==0;
                    wifiLive=net::configured();
                    show(Mood::Idle,idleCaption());
                    message("MMA1 LIVE %u\n",unsigned(liveArmed));
                }
                if(strcmp(cmd,"LOOP")==0 && !busy.exchange(true)){
                    streamConversation(true);
                    show(Mood::Idle,idleCaption());
                    busy=false;
                }
                if(strcmp(cmd,"TEST")==0 && !busy.exchange(true)){
                    // A host playback check never opens either microphone.
                    int samples=exchange(0);
                    if(samples>0 && play(samples))message("MMA1 DONE %08x %u\n",boot,samples);
                    else message("MMA1 TEST_FAILED %08x\n",boot);
                    memset(pcm,0,max_reply*2);
                    show(Mood::Idle,idleCaption());
                    busy=false;
                }
            }
        }
        const auto cmd=action.exchange(Action::None);
        if(cmd==Action::Phone){
            show(Mood::Think,"Finding Wi-Fi");page=Page::Voice;
            if(net::start_setup(instructions,sizeof(instructions))){
                gatewayState="Voice idle";
                setupStart=now();setupStep=1;page=Page::Phone;
            }else{
                net::stop_setup();page=Page::Voice;show(Mood::Error,"Setup failed");vTaskDelay(pdMS_TO_TICKS(1800));
            }
            continue;
        }
        if(cmd==Action::Close){
            page=Page::Voice;net::stop_setup();wifiLive=true;continue;
        }
        if(cmd==Action::Quieter || cmd==Action::Louder){
            if(!adjust_volume(cmd==Action::Louder?5:-5)){
                page=Page::Voice;show(Mood::Error,"Volume error");vTaskDelay(pdMS_TO_TICKS(1600));
            }
            continue;
        }
        if(cmd==Action::Test){
            page=Page::Voice;
            for(unsigned i=0;i<rate;++i){
                float phase=(i%(rate/2))/float(rate/2);
                pcm[i]=int16_t(6500*sinf(3.14159265f*phase)*sinf((i<rate/2?330.f:440.f)*6.2831853f*phase));
            }
            if(!play(rate)){show(Mood::Error,"Audio error");vTaskDelay(pdMS_TO_TICKS(1600));}
            continue;
        }
        if(cmd!=Action::Talk)continue;
        if(!net::configured() && !liveArmed && wifiLive){
            show(Mood::Error,"Set up Wi-Fi");vTaskDelay(pdMS_TO_TICKS(1600));continue;
        }
        if(useGateway()){
            show(Mood::Think,"Connecting");
            Gateway gateway;
            gatewayState="Contacting server";
            const char *problem=gateway.open();
            if(!problem)gatewayState="Voice connected";
            if(!problem && !streamConversation(false,&gateway))problem="Live link lost";
            gatewayState=problem?problem:"Voice idle";
            if(problem){show(Mood::Error,problem);vTaskDelay(pdMS_TO_TICKS(1900));}
            continue;
        }
        if(liveArmed){
            show(Mood::Think,"Connecting");
            if(!streamConversation(false)){
                show(Mood::Error,"Live link lost");vTaskDelay(pdMS_TO_TICKS(1600));
            }
            continue;
        }
        const unsigned n=record();
        const char *err=nullptr;
        if(!n)err="Hold longer";
        else if(n<rate/4)err="Hold longer";
        else {
            show(Mood::Think,"Thinking");
            bool direct=net::configured();
            int samples=direct?net::turn(pcm,n,max_reply):int(exchange(n));
            if(samples<=0)err=!direct&&samples==0?"Check relay":samples==-401?"Check token":samples==-1?"Check Wi-Fi":"Server error";
            else if(!play(samples))err="Audio error";
            else message("MMA1 DONE %08x %u\n",boot,samples);
        }
        memset(pcm,0,max_reply*2);
        if(err){message("MMA1 ERROR %08x %u\n",boot,n);show(Mood::Error,err);vTaskDelay(pdMS_TO_TICKS(1800));}
    }
}
}
extern "C" void app_main(){
    boot=esp_random();
    pixels=static_cast<uint16_t*>(heap_caps_malloc(360*360*2,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    pcm=static_cast<int16_t*>(heap_caps_malloc(max_reply*2,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT));
    ESP_ERROR_CHECK(pixels && pcm?ESP_OK:ESP_ERR_NO_MEM);
    ESP_ERROR_CHECK(bsp_display_start()?ESP_OK:ESP_FAIL);
    busy=true;
    if(!bsp_display_lock(UINT32_MAX))return;
    auto screen=lv_screen_active();
    lv_obj_remove_flag(screen,LV_OBJ_FLAG_SCROLLABLE);
    canvas=lv_canvas_create(screen);
    lv_canvas_set_buffer(canvas,pixels,360,360,LV_COLOR_FORMAT_RGB565);
    lv_obj_add_flag(canvas,LV_OBJ_FLAG_CLICKABLE);
    lv_obj_remove_flag(canvas,LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_add_event_cb(canvas,touch,LV_EVENT_ALL,nullptr);
    label=lv_label_create(screen);
    lv_obj_remove_flag(label,LV_OBJ_FLAG_CLICKABLE);
    lv_obj_set_style_text_font(label,&lv_font_montserrat_14,0);
    lv_obj_set_style_text_color(label,lv_color_hex(0xfff3d7),0);
    lv_obj_set_style_text_font(label,&lv_font_montserrat_22,0);
    lv_obj_align(label,LV_ALIGN_CENTER,0,74);
    auto text=[&](const char *s,int y,const lv_font_t *font){
        auto w=lv_label_create(screen);
        lv_obj_remove_flag(w,LV_OBJ_FLAG_CLICKABLE);
        lv_obj_set_style_text_font(w,font,0);
        lv_obj_set_style_text_color(w,lv_color_hex(0xffc079),0);
        lv_obj_set_style_text_align(w,LV_TEXT_ALIGN_CENTER,0);
        lv_label_set_text(w,s);
        lv_obj_align(w,LV_ALIGN_CENTER,0,y);
        return w;
    };
    title=text("MISS MINUTE",-115,&lv_font_montserrat_16);
    hint=text("",-84,&lv_font_montserrat_20);
    detail=text("",107,&lv_font_montserrat_16);
    panel=text("",0,&lv_font_montserrat_20);
    lv_obj_set_style_text_line_space(panel,6,0);
    lv_obj_add_flag(panel,LV_OBJ_FLAG_HIDDEN);
    stepTitle=text("",-122,&lv_font_montserrat_18);
    stepHelp=text("",124,&lv_font_montserrat_16);
    qr=lv_qrcode_create(screen);
    lv_qrcode_set_size(qr,200);
    lv_qrcode_set_quiet_zone(qr,true);
    lv_qrcode_set_dark_color(qr,lv_color_black());
    lv_qrcode_set_light_color(qr,lv_color_white());
    lv_obj_align(qr,LV_ALIGN_CENTER,0,0);
    lv_obj_remove_flag(qr,LV_OBJ_FLAG_CLICKABLE);
    net::init();
    load_volume();
    redraw(nullptr);
    lv_timer_create(redraw,50,nullptr);
    bsp_display_unlock();
    ESP_ERROR_CHECK(bsp_display_brightness_set(60));
    ESP_ERROR_CHECK(bsp_display_show());
    usb_serial_jtag_driver_config_t usb={};
    usb.rx_buffer_size=8192;usb.tx_buffer_size=8192;
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
    if(bsp_audio_init_voice_24k()!=ESP_OK || bsp_extra_codec_init()!=ESP_OK ||
       bsp_extra_codec_volume_set(volume.load(),nullptr)!=ESP_OK ||
       bsp_extra_audio_session_acquire(BSP_EXTRA_AUDIO_OWNER_RECORDER)!=ESP_OK){
        show(Mood::Error,"Audio error");return;
    }
    esp_log_level_set("*",ESP_LOG_NONE);
    ESP_ERROR_CHECK(xTaskCreate(voice,"minute_voice",24576,nullptr,5,&worker)==pdPASS?ESP_OK:ESP_ERR_NO_MEM);
}
