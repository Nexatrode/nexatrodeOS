#include "cors_policy.h"
#include <cassert>
int main(){
 using namespace NativeCORS;
 assert(allow("*","https://a.example",false,""));
 assert(allow("https://a.example","https://a.example",false,""));
 assert(!allow("","https://a.example",false,""));
 assert(!allow("https://b.example","https://a.example",false,""));
 assert(!allow("https://a.example, https://a.example","https://a.example",false,""));
 assert(!allow("*","https://a.example",true,"true"));
 assert(!allow("https://a.example","https://a.example",true,"True"));
 assert(!allow("https://a.example","https://a.example",true,""));
 assert(allow("https://a.example","https://a.example",true,"true"));
}
