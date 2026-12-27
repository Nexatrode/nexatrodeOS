#include "policy.h"
#include <cassert>
int main() {
 using namespace HTTPSPolicy;
 assert(redirect_allowed(true, false, true, 1));
 assert(!redirect_allowed(false, false, true, 1));
 assert(redirect_allowed(false, true, true, 1));
 assert(!redirect_allowed(true, false, false, 1));
 assert(!redirect_allowed(true, true, true, 5));
 assert(allowed("https://example.org/",18443,18444));
 assert(allowed("https://example.com/",18443,18444));
 assert(!allowed("http://example.org/",18443,18444));
 assert(!allowed("https://user@example.org/",18443,18444));
 assert(!allowed("https://example.org:8443/",18443,18444));
 assert(!allowed("https://example.org:18443/",18443,18444));
 assert(allowed("https://10.0.2.2:18443/",18443,18444));
 assert(!allowed("https://10.0.2.2:18445/",18443,18444));
 assert(same_origin("https://example.org/a", "https://example.org/b"));
 assert(!same_origin("https://example.org/a", "https://example.org.evil/b"));
}
