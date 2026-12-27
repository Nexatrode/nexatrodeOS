/* SPDX-License-Identifier: BSD-2-Clause */
/* Diskless fixture only. These hooks and loader are not a browser integration. */
#include <libxml/parser.h>
#include <libxml/tree.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/time.h>
#ifdef LADYBIRD_SRI_TEST
#include <AK/ByteBuffer.h>
#include <AK/Base64.h>
#include <LibWeb/SRI/SRI.h>
#include "sri-port/LibCrypto/Hash/SHA2.h"
#endif
#ifdef LADYBIRD_XML_WRAPPER_TEST
#include <LibXML/Parser/Parser.h>
struct ProbeListener final : XML::Listener {
    unsigned starts=0, ends=0, text_calls=0, text_bytes=0;
    bool saw_text=false, saw_nbsp=false;
    void element_start(XML::Name const&, AK::OrderedHashMap<XML::Name, AK::ByteString> const&) override { ++starts; }
    void element_end(XML::Name const&) override { ++ends; }
    void text(AK::StringView value) override { ++text_calls; text_bytes+=value.length(); if(value.contains("hello"sv)) saw_text=true; if(value.contains("\xc2\xa0"sv)) saw_nbsp=true; }
};
#endif

static unsigned denied_loads;
static unsigned file_calls;
extern "C" int open(char const*, int, ...) { ++file_calls; errno=EACCES; return -1; }
extern "C" int stat(char const*, struct stat*) { ++file_calls; errno=EACCES; return -1; }
extern "C" int dup(int) { ++file_calls; errno=EACCES; return -1; }
extern "C" int gettimeofday(struct timeval*, void*) { errno=ENOSYS; return -1; }

static xmlParserInputPtr deny_external(char const*, char const*, xmlParserCtxtPtr)
{
    ++denied_loads;
    return nullptr;
}

static bool parse_ok(char const* text, int options)
{
    auto* doc=xmlReadMemory(text, static_cast<int>(strlen(text)), "fixture.xml", nullptr, options);
    if(!doc) return false;
    auto* root=xmlDocGetRootElement(doc);
    bool good=root && xmlStrEqual(root->name, BAD_CAST "root");
    xmlFreeDoc(doc);
    return good;
}

extern "C" void init()
{
#ifdef LADYBIRD_SRI_TEST
    auto bytes = MUST(AK::ByteBuffer::copy("abc"sv.bytes()));
    auto matches = [&](AK::StringView metadata, bool expected) {
        auto result = Web::SRI::do_bytes_match_metadata_list(bytes, metadata);
        return !result.is_error() && result.value() == expected;
    };
    constexpr auto a256="sha256-ungWv48Bz+pBQUDeXa4iI7ADYaOWF3qctBD/YfIAFa0="sv;
    constexpr auto a384="sha384-ywB1P0WjXou1oD1pmsZQBycsMqsO3tFjGotgWkP/W+2AhgcroefMI1i67KE0yCWn"sv;
    constexpr auto a512="sha512-3a81oZNherrMQXNJriBBMRLm+k6JqX6iCp7u5ktV05ohkpkqJ0/BqDa6PCOj/uu9RU1EI2Q86A4qmslPpUyknw=="sv;
    bool malformed_tokens=true;
    for (size_t length=1;length<=8;++length) {
        auto const patterns=1u<<length;
        for (unsigned pattern=0;pattern<patterns;++pattern) {
            char separators[8];
            for (size_t i=0;i<length;++i)
                separators[i]=(pattern&(1u<<i))?'?':'-';
            auto separator_view=AK::StringView(separators,length);
            malformed_tokens=malformed_tokens&&matches(separator_view,true);

            char prefixed[8+sizeof("sha256-incorrect")-1];
            memcpy(prefixed,separators,length);
            memcpy(prefixed+length,"sha256-incorrect",sizeof("sha256-incorrect")-1);
            malformed_tokens=malformed_tokens&&matches(AK::StringView(prefixed,length+sizeof("sha256-incorrect")-1),true);

            char suffixed[sizeof("sha256-incorrect")-1+8];
            memcpy(suffixed,"sha256-incorrect",sizeof("sha256-incorrect")-1);
            memcpy(suffixed+sizeof("sha256-incorrect")-1,separators,length);
            malformed_tokens=malformed_tokens&&matches(AK::StringView(suffixed,sizeof("sha256-incorrect")-1+length),false);

            char followed_by_mismatch[8+1+sizeof("sha256-incorrect")-1];
            memcpy(followed_by_mismatch,separators,length);
            followed_by_mismatch[length]=' ';
            memcpy(followed_by_mismatch+length+1,"sha256-incorrect",sizeof("sha256-incorrect")-1);
            malformed_tokens=malformed_tokens&&matches(AK::StringView(followed_by_mismatch,length+1+sizeof("sha256-incorrect")-1),false);
        }
    }
    bool ok=matches(a256,true) && matches(a384,true) && matches(a512,true)
        && matches("sha256-incorrect"sv,false)
        && matches("sha256-ungWv48Bz+pBQUDeXa4iI7ADYaOWF3qctBD/YfIAFa0= sha512-incorrect"sv,false)
        && matches("unknown-incorrect"sv,true)
        && matches("?"sv,true) && matches("???"sv,true)
        && matches("-"sv,true) && matches("--"sv,true) && matches("-?"sv,true)
        && matches("?sha256-incorrect"sv,true) && matches("-sha256-incorrect"sv,true)
        && matches("sha256-incorrect ?"sv,false)
        && matches("sha256--ungWv48Bz+pBQUDeXa4iI7ADYaOWF3qctBD/YfIAFa0="sv,false)
        && malformed_tokens;
    auto span_bytes = "abc"sv.bytes();
    auto span_sha256 = Crypto::Hash::SHA256::hash(span_bytes);
    auto span_sha384 = Crypto::Hash::SHA384::hash(span_bytes);
    auto span_sha512 = Crypto::Hash::SHA512::hash(span_bytes);
    ok = ok && MUST(AK::encode_base64(span_sha256.bytes())) == "ungWv48Bz+pBQUDeXa4iI7ADYaOWF3qctBD/YfIAFa0="sv
        && MUST(AK::encode_base64(span_sha384.bytes())) == "ywB1P0WjXou1oD1pmsZQBycsMqsO3tFjGotgWkP/W+2AhgcroefMI1i67KE0yCWn"sv
        && MUST(AK::encode_base64(span_sha512.bytes())) == "3a81oZNherrMQXNJriBBMRLm+k6JqX6iCp7u5ktV05ohkpkqJ0/BqDa6PCOj/uu9RU1EI2Q86A4qmslPpUyknw=="sv;
    auto empty = MUST(AK::ByteBuffer::copy(""sv.bytes()));
    auto large = MUST(AK::ByteBuffer::create_uninitialized(1000));
    memset(large.data(), 'a', large.size());
    auto check = [&](AK::ByteBuffer const& input, AK::StringView metadata) {
        auto result = Web::SRI::do_bytes_match_metadata_list(input, metadata);
        return !result.is_error() && result.value();
    };
    ok = ok && check(empty, "sha256-47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU="sv)
        && check(empty, "sha384-OLBgp1GsljhM2TJ+sbHjaiH9txEUvgdDTAzHv2P24donTt6/529l+9Ua0vFImLlb"sv)
        && check(empty, "sha512-z4PhNX7vuL3xVChQ1m2AB9Yg5AULVxXcg/SpIdNs6c5H0NE8XYXysP+DGNKHfuwvY7kxvUdBeoGlODJ6+SfaPg=="sv)
        && check(large, "sha256-Qe3s5C1j6Nm/UVqbppMuHCDLyfWl0TRkWttdsblzfqM="sv)
        && check(large, "sha384-9USAaJxrCxHQMDKF2agbIak7ymulobRHJ2XcpNpF7jKAgtRpxlDNO2GxbTJmq4zt"sv)
        && check(large, "sha512-Z7pVNaRuP4bb++2Mu68BJcdu1Un/iwueA+DIjPkPpjT6exK0fXe2lN5Iis6NmmWWfclt9ZlyfTKSqNnUR3Cclw=="sv);
    printf(ok?"SRI|PASS|vectors-and-precedence\n":"SRI|FAIL|vectors-and-precedence\n");
#endif
    xmlSetExternalEntityLoader(deny_external);
    constexpr int base=XML_PARSE_NONET | XML_PARSE_NOWARNING | XML_PARSE_NOERROR;
    bool plain=parse_ok("<root><child>hello</child></root>",base);
    bool malformed=!parse_ok("<root><child></root>",base);
    bool local=parse_ok("<!DOCTYPE root SYSTEM 'file:///private/fixture-should-not-exist'><root/>",base | XML_PARSE_DTDLOAD);
    bool network=parse_ok("<!DOCTYPE root SYSTEM 'https://fixture.invalid/blocked.dtd'><root/>",base | XML_PARSE_DTDLOAD);
    printf("XMLPROBE|plain=%u|malformed=%u|local=%u|network=%u|denied=%u|file_calls=%u\n",plain,malformed,local,network,denied_loads,file_calls);
    if(plain && malformed && local && network && denied_loads==2 && file_calls==0)
        printf("XMLPROBE|PASS|diskless-deny-loader\n");
    else
        printf("XMLPROBE|FAIL|diskless-deny-loader\n");
#ifdef LADYBIRD_XML_WRAPPER_TEST
    ProbeListener listener;
    XML::Parser parser("<root><child>hello &amp; world</child></root>"sv);
    auto result=parser.parse_with_listener(listener);
    ProbeListener broken_listener;
    XML::Parser broken("<root><child></root>"sv);
    auto bad=broken.parse_with_listener(broken_listener);
    ProbeListener external_listener;
    XML::Parser external("<!DOCTYPE root SYSTEM 'file:///private/fixture-should-not-exist'><root/>"sv);
    auto ext=external.parse_with_listener(external_listener);
    ProbeListener entity_listener;
    XML::Parser entity("<!DOCTYPE root [<!ENTITY x SYSTEM 'file:///private/fixture-should-not-exist'>]><root>&x;</root>"sv);
    auto entity_result=entity.parse_with_listener(entity_listener);
    unsigned resolver_calls=0;
    XML::Parser::Options named_options;
    named_options.resolve_named_html_entity=[&](AK::StringView name)->AK::Optional<AK::String>{
        ++resolver_calls;if(name=="nbsp"sv)return MUST(AK::String::from_utf8("\xc2\xa0"sv));return {};
    };
    ProbeListener named_listener;
    XML::Parser named("<!DOCTYPE html PUBLIC '-//W3C//DTD XHTML 1.0 Strict//EN' 'https://fixture.invalid/xhtml.dtd'><html>&nbsp;</html>"sv,move(named_options));
    auto named_result=named.parse_with_listener(named_listener);
    static char deep[35010];
    auto depth_test=[&](unsigned count) {
        unsigned cursor=0;
        for(unsigned i=0;i<count;++i){memcpy(deep+cursor,"<a>",3);cursor+=3;}
        for(unsigned i=0;i<count;++i){memcpy(deep+cursor,"</a>",4);cursor+=4;}
        ProbeListener depth_listener;XML::Parser depth(AK::StringView(deep,cursor));
        return depth.parse_with_listener(depth_listener).is_error();
    };
    bool at_limit_rejected=depth_test(5000), over_limit_rejected=depth_test(5001);
    ProbeListener expansion_listener;
    XML::Parser expansion("<!DOCTYPE root [<!ENTITY a '1234567890'><!ENTITY b '&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;'><!ENTITY c '&b;&b;&b;&b;&b;&b;&b;&b;&b;&b;'>]><root>&c;</root>"sv);
    auto expansion_result=expansion.parse_with_listener(expansion_listener);
    ProbeListener amplification_listener;
    auto const amplification_source="<!DOCTYPE root [<!ENTITY a '1234567890'><!ENTITY b '&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;'><!ENTITY c '&b;&b;&b;&b;&b;&b;&b;&b;&b;&b;'><!ENTITY d '&c;&c;&c;&c;&c;&c;&c;&c;&c;&c;'><!ENTITY e '&d;&d;&d;&d;&d;&d;&d;&d;&d;&d;'><!ENTITY f '&e;&e;&e;&e;&e;&e;&e;&e;&e;&e;'><!ENTITY g '&f;&f;&f;&f;&f;&f;&f;&f;&f;&f;'>]><root>&g;</root>"sv;
    XML::Parser amplification(amplification_source);
    auto amplification_result=amplification.parse_with_listener(amplification_listener);
    ProbeListener recovery_listener;XML::Parser recovery("<root><child>hello</child></root>"sv);auto recovery_result=recovery.parse_with_listener(recovery_listener);
    bool recovered=!recovery_result.is_error() && recovery_listener.starts==2 && recovery_listener.ends==2 && recovery_listener.saw_text;
    bool wrapper_ok=!result.is_error() && bad.is_error() && !ext.is_error() && listener.starts==2 && listener.ends==2 && listener.saw_text && entity_listener.text_calls==0 && !named_result.is_error() && named_listener.saw_nbsp && resolver_calls>0 && !at_limit_rejected && over_limit_rejected && expansion_listener.text_bytes<=1024 && amplification_result.is_error() && amplification_listener.text_bytes<1000000 && recovered && file_calls==0;
    printf("XMLWRAPPER|valid=%u|invalid=%u|external=%u|entity_ok=%u|entity_text=%u|named_ok=%u|nbsp=%u|resolver_calls=%u|depth_5000_ok=%u|depth_5001_rejected=%u|expansion_ok=%u|expansion_bytes=%u|amplification_rejected=%u|amplification_bytes=%u|recovered=%u|starts=%u|ends=%u|denied=%u|file_calls=%u\n",!result.is_error(),bad.is_error(),!ext.is_error(),!entity_result.is_error(),entity_listener.text_calls,!named_result.is_error(),named_listener.saw_nbsp,resolver_calls,!at_limit_rejected,over_limit_rejected,!expansion_result.is_error(),expansion_listener.text_bytes,amplification_result.is_error(),amplification_listener.text_bytes,recovered,listener.starts,listener.ends,denied_loads,file_calls);
    printf(wrapper_ok?"XMLWRAPPER|PASS|upstream-listener\n":"XMLWRAPPER|FAIL|upstream-listener\n");
    XML::Parser tree_valid("<root><child>hello</child></root>"sv);
    auto tree=tree_valid.parse();
    bool tree_good=!tree.is_error() && tree.value().root().is_element() && tree.value().root().as_element().name=="root"sv && tree.value().root().as_element().children.size()==1;
    unsigned rejected=0;
    for(unsigned i=0;i<8;++i){XML::Parser candidate(amplification_source);if(candidate.parse().is_error())++rejected;}
    XML::Parser tree_recovery("<root><child>again</child></root>"sv);auto after=tree_recovery.parse();
    bool tree_recovered=!after.is_error() && after.value().root().is_element() && after.value().root().as_element().children.size()==1;
    printf("XMLTREE|valid=%u|failed_results=%u|recovered=%u|file_calls=%u\n",tree_good,rejected,tree_recovered,file_calls);
    printf(tree_good && rejected==8 && tree_recovered && file_calls==0?"XMLTREE|PASS|discard-failed-tree\n":"XMLTREE|FAIL|discard-failed-tree\n");
#endif
}
extern "C" void notified(unsigned long) {}
