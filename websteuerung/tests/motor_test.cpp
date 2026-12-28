#include <cassert>
#include <iostream>
#include "Arduino.h"
uint32_t fake_us=0;
int pulse_count=0;
SerialMock Serial;
#include "../steuerung.ino.cpp"
void command(const char* value){Serial.send(value);loop();}
void advance(uint32_t us){fake_us+=us;loop();}
int main(){
    setup(); assert(!running);
    command("M0,3,42\n"); assert(running);
    for(int i=0;i<3;i++)advance(intervalUs+10);
    assert(!running && moveDone==3 && moveState=='D' && pulse_count==3);
    Serial.output.clear(); command("H\n"); assert(Serial.output=="D,42,3,3\n");
    command("M1,10,43\n"); advance(intervalUs+10); command("S\n");
    assert(!running && moveState=='A' && moveDone==1);
    command("M0,200001,44\n"); assert(!running);
    command("M0,5,45\n"); advance(3001000); assert(!running && moveState=='A');
    command("M0,800,46\n"); assert(intervalUs==28571); uint32_t first=intervalUs;
    for(int i=0;i<300;i++){ command("H\n"); advance(intervalUs+10); }
    assert(intervalUs==2000 && intervalUs<first);
    for(int i=0;i<250;i++){ command("H\n"); advance(intervalUs+10); }
    assert(intervalUs>2000);
    while(running){ command("H\n"); advance(intervalUs+10); }
    assert(moveDone==800 && moveState=='D');
    for(int n:{1,10,199,200,500,601,1000}){
        segment(n,0,49,false);
        uint32_t t[1000];
        for(int i=0;i<n;++i){
            t[i]=intervalUs;
            if(i && i<=n/2)assert(t[i]<=t[i-1]);
            command("H\n");advance(intervalUs+10);
        }
        for(int i=0;i<n;++i)assert(t[i]==t[n-1-i]);
        assert(!running && moveDone==(uint32_t)n && t[0]==28571);
    }
    command("G00\n"); assert(intervalUs==66485); command("S\n");
    Serial.output.clear();command("Q\n"); assert(Serial.output=="PANO,2\n");
    command("P3,4,50\n"); assert(!running && !holding);
    command("P0,0,51\n"); assert(holding && !running && !pin_values[8]);
    int start=pulse_count;
    command("P-25,100,52\n");assert(pin_values[2]==LOW && pin_values[3]==HIGH);
    while(running)advance(intervalUs+1);
    assert(pulse_count-start==25 && y_count==100 && moveDone==100 && holding);
    command("G11\n");assert(!running);
    command("P5,-2,53\n");while(running)advance(intervalUs+1);
    assert(pulse_count-start==30 && y_count==102 && !pin_values[3]);
    command("P2000001,0,54\n");assert(!running);
    advance(3001000);assert(!holding && pin_values[8] && moveState=='A');
    command("P10,0,55\n");assert(!running);
    command("P0,0,56\n");command("P0,50,57\n");advance(intervalUs+10);command("S\n");
    assert(!running && !holding && moveState=='A' && y_count==103);
    std::cout << "OK: step count, smooth acceleration and deceleration, slow rate, stop, watchdog\n";
}
