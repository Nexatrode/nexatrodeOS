# SPDX-License-Identifier: BSD-2-Clause
import sys

def emit(root,base,stage):
 sys.path.append(str(root/'experiments/ladybird-native-layout'))
 from extend import patch
 text=(base/'Location.cpp').read_text()
 text=patch(text,'WebIDL::ExceptionOr<void> Location::navigate(',"""auto& owner=as<HTML::Window>(HTML::relevant_global_object(*this));
return NativeFragments::navigate(owner.associated_document(),url,history_handling==Bindings::NavigationHistoryBehavior::Replace || (!owner.associated_document().is_completely_loaded() && !owner.has_transient_activation()));""")
 text=patch(text,'void Location::reload() const',"""auto& owner=as<HTML::Window>(HTML::relevant_global_object(*this));
NativeFragments::reload(owner.associated_document());""")
 # The native profile resolves Location strings against the active UTF-8
 # document URL. The full environment-settings encoding service is outside
 # this compact upstream slice and remains a later port.
 text=text.replace('auto url = entry_settings_object().encoding_parse_url(new_href.to_byte_string());','auto href_bytes = new_href.to_byte_string();\n    auto url = URL::Parser::basic_parse(href_bytes.view(), relevant_document->url());')
 text=text.replace('auto replace_url = entry_settings_object().parse_url(url);','auto url_bytes = url.to_byte_string();\n    auto replace_url = URL::Parser::basic_parse(url_bytes.view(), relevant_document()->url());')
 text=text.replace('auto assign_url = entry_settings_object().parse_url(url);','auto url_bytes = url.to_byte_string();\n    auto assign_url = URL::Parser::basic_parse(url_bytes.view(), relevant_document->url());')
 assert 'entry_settings_object().encoding_parse_url' not in text
 assert 'entry_settings_object().parse_url(url)' not in text
 (stage/'Location.cpp').write_text(text)
