#include "features.hpp"
extern "C" void extract(const int16_t *microphone,const int16_t *reference,int frames,float *out){
    fd::Spectrum spectrum;
    int16_t tdm[240*4]{};
    for(int i=0;i<frames;i++){
        for(int half=0;half<2;half++){
            for(int j=0;j<240;j++){
                tdm[j*4]=*reference++;
                tdm[j*4+1]=tdm[j*4+3]=*microphone++;
            }
            spectrum.add(tdm,half);
        }
        spectrum.measure();
        attribution::features(spectrum,out+i*attribution::inputs);
    }
}
