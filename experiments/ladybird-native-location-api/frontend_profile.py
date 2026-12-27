# SPDX-License-Identifier: BSD-2-Clause
def emit(base,stage):
 text=(base/'painter.cpp').read_text()
 old=''' if(!NativePaint::same_document(url,replace?NativePaint::NavKind::Replace:NativePaint::NavKind::Push,-1))
  return Web::WebIDL::NotSupportedError::create(document.realm(),"Only same-document Location navigation is available"_utf16);
 return {};
}
size_t history_length()'''
 new=''' auto mode=replace?NativePaint::NavKind::Replace:NativePaint::NavKind::Push;
 if(NativePaint::same_document(url,mode,-1))return {};
 if(!NativePaint::active_document->url().origin().is_same_origin(url.origin())||!NativeHTTPS::allowed(url))
  return Web::WebIDL::NotSupportedError::create(document.realm(),"Location is outside the active same-origin HTTPS boundary"_utf16);
 auto bytes=serialized.to_byte_string();
 NativePaint::open_location(bytes.characters(),mode);
 return {};
}
void reload(Web::DOM::Document& document){
 if(NativePaint::active_document.ptr()!=&document||!NativeScripts::active(document))return;
 NativePaint::reload();
}
size_t history_length()'''
 assert text.count(old)==1,'native fragment Location adapter anchor missing or ambiguous'
 text=text.replace(old,new)
 (stage/'painter.cpp').write_text(text)
