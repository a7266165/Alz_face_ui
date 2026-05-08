#include <FastLED.h>

#define NUM_LEDS 27
#define DATA_PIN 13
#define NUM_CYCLES 3

volatile bool StopRequested = false;
CRGB leds[NUM_LEDS];
String CommandString = "";

void setup() {
  FastLED.addLeds<WS2811, DATA_PIN, GRB>(leds, NUM_LEDS);
  Serial.begin(9600);
  
}

void loop() {
  if (StopRequested == true) {
    for (int i = 0; i < NUM_LEDS; i++){
      leds[i] = CRGB::Black;
    }
    FastLED.show();
    StopRequested = false;
  }
  handleSerialCommand();
}


//======= Create receive command string  =======//
void handleSerialCommand() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n') {
      CommandString.trim();
      if (CommandString == "flash_white_light_3_times" || CommandString == "1") {
        flash_white_light_3_times();
      } else if (CommandString == "LED_cycle_3_times" || CommandString == "2") {
        LED_cycle_3_times();
      } else if (CommandString == "c" || CommandString == "C"){
        StopRequested = true;
      } else {
        Serial.println("Unknown Command : " + CommandString);
      }
      CommandString = "";
    } else {
      CommandString += c;
    }
  }
}



//======= Create interrupt keyboard =======//
void CheckStop() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == 'c' || c == 'C') {
      StopRequested = true;
    }
  }
}


//======= 單顆閃三次 =======//
void flash_white_light_3_times() {
  for (int flash = 0; flash < 3; flash++) {

    CheckStop();
    if (StopRequested == true) {
      leds[13] = CRGB::Black;
      FastLED.show();
      StopRequested = false;
      return;
    }
    leds[13] = CRGB::White;
    FastLED.show();
    delay(500);

    CheckStop();
    if (StopRequested == true) {
      leds[13] = CRGB::Black;
      FastLED.show();
      StopRequested = false;
      return;
    }
    leds[13] = CRGB::Black;
    FastLED.show();
    delay(500);
  }

  for (int i = 0; i < NUM_LEDS; i++){
    leds[i] = CRGB::Black;
  }
  FastLED.show();
  StopRequested = false;
}

void LED_cycle_3_times() {
  uint8_t hue = 0;
  int center = 13;

  for (int cycle = 0; cycle < 3; cycle++) {

    for (int i = center; i < NUM_LEDS; i++) {
      CheckStop();
      if (StopRequested) { clearAll(); return; }

      leds[i] = CHSV(hue, 255, 255);
      if (i > center) leds[i - 1] = CRGB::Black;
      
      FastLED.show();
      delay(250); 
      hue += 5;
    }
    leds[NUM_LEDS - 1] = CRGB::Black;
    FastLED.show(); 

    for (int i = NUM_LEDS - 1; i >= 0; i--) {
      CheckStop();
      if (StopRequested) { clearAll(); return; }

      leds[i] = CHSV(hue, 255, 255);
      if (i < NUM_LEDS - 1) leds[i + 1] = CRGB::Black;
      
      FastLED.show();
      delay(250);
      hue += 5;
    }
    leds[0] = CRGB::Black;
    FastLED.show();

    for (int i = 0; i <= center; i++) {
      CheckStop();
      if (StopRequested) { clearAll(); return; }
      
      if (i < center) {
        leds[i] = CHSV(hue, 255, 255);
        if (i > 0) leds[i - 1] = CRGB::Black;
        FastLED.show();
        delay(250);
        hue += 5;
      } else {
        leds[center - 1] = CRGB::Black; 
        FastLED.show();
      }
    }
  }
  leds[center] = CHSV(hue, 255, 255);
  FastLED.show();
  delay(250);
  leds[center] = CRGB::Black;
  FastLED.show();
  clearAll();
}

void clearAll() {
  FastLED.clear();
  FastLED.show();
  StopRequested = false;
}