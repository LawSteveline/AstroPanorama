#include <Arduino.h>

// HW-702. ENABLE is shared, active low. Positive displacement uses DIR HIGH.
const uint8_t STEP_PIN=5, DIR_PIN=2, Y_STEP=6, Y_DIR=3, ENABLE_PIN=8;
// S-curve in normalized time t, speed 35 + 465*(3*t*t - 2*t*t*t) pulses/s.
// Invert its integral for n/300 = (35*t + 465*(t^3 - t^4/2))/267.5.
// Store rounded period in flash so both axes use the same low-jitter clock.
#ifdef __AVR__
#include <avr/pgmspace.h>
#else
#define PROGMEM
#endif
const uint32_t RAMP_LENGTH=300UL;
const uint16_t periods[RAMP_LENGTH+1] PROGMEM={
  28571,27874,26116,23906,21697,19697,17964,16485,15227,14152,13229,12429,
  11732,11119,10576,10092,9659,9268,8913,8591,8296,8025,7775,7544,
  7330,7131,6945,6771,6608,6455,6311,6175,6047,5925,5810,5700,
  5596,5497,5402,5312,5226,5143,5064,4988,4915,4846,4778,4714,
  4651,4591,4533,4477,4424,4371,4321,4272,4225,4179,4135,4091,
  4050,4009,3970,3931,3894,3858,3823,3789,3755,3723,3691,3660,
  3630,3601,3572,3544,3517,3490,3464,3439,3414,3389,3366,3342,
  3319,3297,3275,3254,3233,3213,3192,3173,3153,3135,3116,3098,
  3080,3062,3045,3028,3012,2996,2980,2964,2949,2934,2919,2904,
  2890,2876,2862,2848,2835,2822,2809,2796,2783,2771,2759,2747,
  2735,2724,2712,2701,2690,2679,2668,2658,2647,2637,2627,2617,
  2607,2598,2588,2579,2570,2561,2552,2543,2534,2526,2517,2509,
  2501,2493,2485,2477,2469,2461,2454,2446,2439,2432,2424,2417,
  2410,2404,2397,2390,2384,2377,2371,2364,2358,2352,2346,2340,
  2334,2328,2322,2316,2311,2305,2300,2294,2289,2284,2279,2273,
  2268,2263,2258,2254,2249,2244,2239,2235,2230,2226,2221,2217,
  2212,2208,2204,2200,2196,2192,2188,2184,2180,2176,2172,2168,
  2165,2161,2158,2154,2151,2147,2144,2140,2137,2134,2131,2128,
  2124,2121,2118,2115,2112,2110,2107,2104,2101,2098,2096,2093,
  2090,2088,2085,2083,2080,2078,2076,2073,2071,2069,2067,2065,
  2062,2060,2058,2056,2054,2052,2050,2049,2047,2045,2043,2042,
  2040,2038,2037,2035,2033,2032,2030,2029,2028,2026,2025,2024,
  2022,2021,2020,2019,2018,2017,2016,2015,2014,2013,2012,2011,
  2010,2009,2008,2008,2007,2006,2006,2005,2004,2004,2003,2003,
  2003,2002,2002,2001,2001,2001,2001,2000,2000,2000,2000,2000,
  2000,
};
bool running=false, finiteMove=false, rampFast=false, holding=false, overflowed=false;
uint32_t lastHeartbeat=0, nextStep=0, intervalUs=66485;
uint16_t rampSteps=0;
char buffer[44]; uint8_t pos=0;
char moveState='I';
uint32_t moveId=0, moveDone=0, moveTarget=0;
uint32_t dx=0,dy=0,errorX=0,errorY=0;

uint32_t rampInterval(uint32_t n){
  if(n>RAMP_LENGTH)n=RAMP_LENGTH;
#ifdef __AVR__
  return pgm_read_word(&periods[n]);
#else
  return periods[n];
#endif
}
void stopMotor(){
  running=false;
  holding=false;
  finiteMove=false;
  digitalWrite(ENABLE_PIN,HIGH);
  digitalWrite(STEP_PIN,LOW);
  digitalWrite(Y_STEP,LOW);
}
void abortMove(){
  if(finiteMove||holding)moveState='A';
  stopMotor();
}
void setup(){
  digitalWrite(ENABLE_PIN,HIGH);
  pinMode(ENABLE_PIN,OUTPUT);
  pinMode(STEP_PIN,OUTPUT); pinMode(DIR_PIN,OUTPUT);
  pinMode(Y_STEP,OUTPUT); pinMode(Y_DIR,OUTPUT);
  Serial.begin(9600); stopMotor(); Serial.println(F("READY"));
}
void beginMove(bool fast){
  rampFast=fast; rampSteps=0;
  intervalUs=fast?rampInterval(0):66485UL;
  lastHeartbeat=millis();
  digitalWrite(ENABLE_PIN,LOW);
  nextStep=micros()+intervalUs; running=true;
}
void segment(long x,long y,uint32_t id,bool pano){
  // The host must explicitly arm a fresh hold with P0,0,id. A reset or
  // watchdog timeout therefore cannot resume at an unknown coordinate.
  if(running || !id || (holding && !pano) || (pano && (x||y) && !holding))return;
  moveId=id; moveDone=0;
  dx=x<0?-x:x; dy=y<0?-y:y;
  moveTarget=dx>dy?dx:dy;
  errorX=errorY=moveTarget/2;
  holding=pano;
  lastHeartbeat=millis();
  if(!moveTarget){
    digitalWrite(ENABLE_PIN,LOW);
    moveState='D';return;
  }
  if(x) digitalWrite(DIR_PIN,x>0?HIGH:LOW);
  if(y) digitalWrite(Y_DIR,y>0?HIGH:LOW);
  moveState='M';finiteMove=true;
  beginMove(true);
}
void status(){
  lastHeartbeat=millis();
  if(moveState!='I'){
    Serial.print(moveState); Serial.print(','); Serial.print(moveId);
    Serial.print(','); Serial.print(moveDone); Serial.print(','); Serial.println(moveTarget);
  }else Serial.println(running ? F("RUN") : F("STOP"));
}
bool bitChar(char c){return c=='0'||c=='1';}
bool coordinate(char *&p,long &value){
  if(*p=='-'){if(p[1]<'0'||p[1]>'9')return false;}
  else if(*p<'0'||*p>'9')return false;
  char *end;
  value=strtol(p,&end,10);
  if(*end!=','||value>2000000L||value<-2000000L)return false;
  p=end+1;return true;
}
uint32_t parseId(char* p){
  if(*p<'1'||*p>'9')return 0;
  char* end;
  unsigned long n=strtoul(p,&end,10);
  return *end||n>4000000000UL?0:n;
}
void dispatch(){
  if(!pos)return;
  if(buffer[0]=='S'){abortMove();Serial.println(F("STOP"));return;}
  if(pos==1){
    if(buffer[0]=='V') Serial.println(F("VER,1")); // legacy tracker protocol
    if(buffer[0]=='Q') Serial.println(F("PANO,2"));
    if(buffer[0]=='R') Serial.println(F("RAMP,3"));
    if(buffer[0]=='H') status();
    return;
  }
  if(buffer[0]=='P'){
    char *p=buffer+1;
    long x,y;
    if(coordinate(p,x)&&coordinate(p,y))segment(x,y,parseId(p),true);
    return;
  }
  if(holding||finiteMove||!bitChar(buffer[1]))return;
  if(buffer[0]=='G'&&pos==3&&bitChar(buffer[2])){
    moveState='I';
    digitalWrite(DIR_PIN,buffer[1]=='1'?HIGH:LOW);
    beginMove(buffer[2]=='1');Serial.println(F("RUN"));
  }else if(buffer[0]=='M'&&pos>=6&&buffer[2]==','){
    char *p=buffer+3;
    long n;
    if(coordinate(p,n)&&n>0&&n<=200000L)segment(buffer[1]=='1'?n:-n,0,parseId(p),false);
  }
}
void loop(){
  if((running||holding) && (uint32_t)(millis()-lastHeartbeat)>3000UL)abortMove();
  while(Serial.available()){
    char c=Serial.read();
    if(c=='\n'){
      buffer[pos]=0;
      if(!overflowed)dispatch();
      pos=0;overflowed=false;
    }else if(c!='\r'){
      if(pos<sizeof(buffer)-1 && c>=32 && c<127)buffer[pos++]=c;
      else overflowed=true;
    }
  }
  if(!running||(int32_t)(micros()-nextStep)<0)return;
  bool pulseX=true,pulseY=false;
  if(finiteMove){
    // Integer DDA: both axes finish within one master step.
    errorX+=dx;errorY+=dy;
    pulseX=errorX>=moveTarget;pulseY=errorY>=moveTarget;
    if(pulseX)errorX-=moveTarget;
    if(pulseY)errorY-=moveTarget;
  }
  if(pulseX)digitalWrite(STEP_PIN,HIGH);
  if(pulseY)digitalWrite(Y_STEP,HIGH);
  delayMicroseconds(5);
  digitalWrite(STEP_PIN,LOW);digitalWrite(Y_STEP,LOW);
  if(finiteMove&&++moveDone>=moveTarget){
    moveState='D'; finiteMove=false; running=false;
    if(!holding)stopMotor();
    return;
  }
  if(rampFast){
    if(rampSteps<RAMP_LENGTH)++rampSteps;
    uint32_t n=rampSteps;
    if(finiteMove&&moveTarget-moveDone-1<n)n=moveTarget-moveDone-1;
    intervalUs=rampInterval(n);
  }
  nextStep=micros()+intervalUs;
}
