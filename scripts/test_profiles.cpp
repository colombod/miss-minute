#include "../firmware/main/wifi_setup.hpp"
#include <cassert>
#include <cstdio>

using namespace net;
static Edit parse(std::string values, const Profiles &saved, Config &out){
    out={};
    return parse_setup(values.data(),"abc",saved,out);
}
int main(int argc,char**){
    Config old{"Home","previous!","https://example.vercel.app",""};
    auto fake=std::string("mma1.miss-minute.")+std::string(32,'a')+"."+std::string(86,'x');
    strcpy(old.token,fake.c_str());
    Network legacy[3]={{"Home","replaced!"},{"Lab","laboratory!"},{}};
    auto book=Profiles::migrate(old,legacy);
    assert(book.valid() && book.count()==2 && !strcmp(book.select().pass,"previous!"));
    Config next{};
    auto apply=[&](std::string data,Edit expect){
        auto op=parse("nonce=abc&"+data,book,next);
        assert(op==expect);
        if(op==Edit::Store||op==Edit::Password||op==Edit::Forget)
            assert(edit_profiles(book,op,next));
        assert(book.valid() && !strcmp(book.token,old.token) && !strcmp(book.origin,old.origin));
    };
    assert(parse("nonce=bad&action=forget&confirm=yes&ssid=Home",book,next)==Edit::Invalid);
    apply("action=later&ssid=Hotspot&origin=https%3A%2F%2Fexample.vercel.app&token=&pass=testing%23%2B",Edit::Store);
    assert(book.count()==3 && !strcmp(book.select().ssid,"Home"));
    assert(!strcmp(book.select("Hotspot").pass,"testing#+"));
    assert(!strcmp(book.following("Home").ssid,"Lab"));
    assert(!strcmp(book.following("Lab").ssid,"Hotspot"));
    assert(!strcmp(book.following("Hotspot").ssid,"Home"));
    apply("action=password&ssid=Hotspot&pass=short",Edit::Invalid);
    apply("action=password&ssid=Hotspot&pass=new%20pass%21",Edit::Password);
    assert(!strcmp(book.select("Hotspot").pass,"new pass!"));
    apply("action=connect&ssid=Hotspot",Edit::Join);
    assert(!strcmp(next.pass,"new pass!")&&!strcmp(next.token,old.token));
    apply("action=join&nearby=Home&origin=https%3A%2F%2Fother.vercel.app&token=",Edit::Invalid);
    apply("action=join&nearby=Home&origin=https%3A%2F%2Fexample.vercel.app&token=",Edit::Join);
    assert(!strcmp(next.pass,old.pass));
    if(argc>1){puts(phone_page(book,"<option>Guest</option>","abc","Home").c_str());return 0;}
    apply("action=forget&ssid=Home",Edit::Invalid);
    apply("action=forget&ssid=Home&confirm=yes",Edit::Forget);
    assert(!strcmp(book.select().ssid,"Lab") && book.find("Home")==-1);
    apply("action=password&ssid=Home&pass=notvalid",Edit::Invalid);
    apply("action=forget&ssid=Hotspot&confirm=yes",Edit::Forget);
    apply("action=forget&ssid=Lab&confirm=yes",Edit::Forget);
    assert(book.count()==0 && !*book.select().ssid && !strcmp(book.select().token,old.token));
    assert(book.put("A<&\"","dontshowthis"));
    auto ui=phone_page(book,"","abc","A<&\"");
    assert(ui.find("A&lt;&amp;&quot;")!=std::string::npos && ui.find("dontshowthis")==std::string::npos &&
           ui.find(old.token)==std::string::npos && ui.find("Change password")!=std::string::npos &&
           ui.find("Forget network")!=std::string::npos);
    for(int i=1;i<6;++i)assert(book.put(std::to_string(i).c_str(),"longpassword"));
    assert(!book.put("seventh","longpassword")&&book.count()==6);
    apply("action=later&ssid=X&pass=12345678&origin=https%3A%2F%2Fexample.vercel.app",Edit::Full);
    assert(book.put("5","reordered",true) && !strcmp(book.select().ssid,"5") && book.count()==6);
}
