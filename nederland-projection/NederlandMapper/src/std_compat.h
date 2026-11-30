#pragma once
// Force-included into every compiled file via PROJECT_CFLAGS in config.make.
#ifdef __cplusplus
#include <memory>
#include <string>
#include <vector>
#include <map>
#include <iostream>
#include <sstream>
#include <algorithm>
#include <functional>

// ofxPiMapper's Types/Vec2.* and Vec3.* test OF_VERSION_MAJOR/MINOR without
// including ofConstants.h, so their .cpp files picked the old ofVec2f/ofVec3f
// code while every other file used the glm versions, which broke linking.
#include "ofConstants.h"

using namespace std;
#endif
