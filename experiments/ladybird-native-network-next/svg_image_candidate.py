"""Bounded static SVG image integration for the isolated browser profile."""


def image_source(source):
    helper = r'''
// Bounded upstream path raster: the image adapter accepts a small inert subset.
static Optional<StringView> svg_attribute(StringView tag,StringView name)
{
    size_t cursor=0;
    while(cursor<tag.length()){
        auto found=tag.find(name,cursor);if(!found.has_value())return {};
        size_t start=found.value(),after=start+name.length();
        bool boundary=start==0||tag[start-1]==' '||tag[start-1]==9||tag[start-1]==13||tag[start-1]==10||tag[start-1]=='<';
        cursor=after;if(!boundary)continue;
        size_t i=after;while(i<tag.length()&&(tag[i]==' '||tag[i]==9||tag[i]==13||tag[i]==10))++i;
        if(i>=tag.length()||tag[i++]!='=')continue;
        while(i<tag.length()&&(tag[i]==' '||tag[i]==9||tag[i]==13||tag[i]==10))++i;
        if(i>=tag.length()||(tag[i]!=39&&tag[i]!=34))return {};
        char quote=tag[i++];auto end=tag.find(quote,i);if(!end.has_value())return {};
        return tag.substring_view(i,end.value()-i);
    }
    return {};
}
static Optional<unsigned> svg_integer(StringView tag,StringView name)
{
    auto value_text=svg_attribute(tag,name);if(!value_text.has_value())return {};
    auto value_view=value_text.value();size_t i=0;if(value_view.is_empty()||value_view[i]<'0'||value_view[i]>'9')return {};
    unsigned value=0;while(i<value_view.length()&&value_view[i]>='0'&&value_view[i]<='9'){if(value>100000)return {};value=value*10+unsigned(value_view[i++]-'0');}
    if(i!=value_view.length())return {};
    return value;
}
struct SvgViewBox { float x, y, width, height; };
static Optional<float> svg_number(StringView text,size_t& i)
{
    bool negative=false;if(i<text.length()&&(text[i]=='-'||text[i]=='+'))negative=text[i++]=='-';
    float value=0;bool any=false;
    while(i<text.length()&&text[i]>='0'&&text[i]<='9'){any=true;value=value*10.0f+float(text[i++]-'0');if(value>1000000.0f)return {};}
    if(i<text.length()&&text[i]=='.'){
        ++i;float place=0.1f;
        while(i<text.length()&&text[i]>='0'&&text[i]<='9'){any=true;value+=float(text[i++]-'0')*place;place*=0.1f;}
    }
    if(!any||!__builtin_isfinite(value))return {};
    return negative?-value:value;
}
static Optional<float> svg_float_attribute(StringView tag,StringView name)
{
    auto value=svg_attribute(tag,name);if(!value.has_value())return {};size_t i=0;auto number=svg_number(value.value(),i);if(!number.has_value()||i!=value->length()||number.value()<-4096||number.value()>4096)return {};return number;
}
static Optional<SvgViewBox> svg_view_box(StringView tag)
{
    auto attribute=svg_attribute(tag,"viewBox"sv);if(!attribute.has_value())return {};
    auto text=attribute.value();size_t i=0;float values[4]{};
    for(unsigned n=0;n<4;++n){while(i<text.length()&&(text[i]==' '||text[i]==9||text[i]==13||text[i]==10||text[i]==','))++i;auto value=svg_number(text,i);if(!value.has_value())return {};values[n]=value.value();}
    while(i<text.length()&&(text[i]==' '||text[i]==9||text[i]==13||text[i]==10||text[i]==','))++i;
    if(i!=text.length()||values[2]<=0||values[3]<=0||values[2]>1000000||values[3]>1000000)return {};
    return SvgViewBox{values[0],values[1],values[2],values[3]};
}
static Optional<u32> svg_color_value(StringView fill)
{
    if(fill=="none"sv)return 0u;size_t i=0;if((fill.length()!=7&&fill.length()!=4)||fill[i++]!='#')return {};
    auto digits=fill.length()==4?3u:6u;u32 color=0;
    for(unsigned n=0;n<digits;++n){if(i>=fill.length())return {};char c=fill[i++];unsigned digit=c>='0'&&c<='9'?unsigned(c-'0'):c>='a'&&c<='f'?unsigned(c-'a'+10):c>='A'&&c<='F'?unsigned(c-'A'+10):16;if(digit>15)return {};color=(color<<4)|digit;if(digits==3)color=(color<<4)|digit;}
    return 0xff000000u|color;
}
static Optional<StringView> svg_local_paint_id(StringView value)
{
    if(!value.starts_with("url(#"sv)||!value.ends_with(")"sv)||value.length()<7||value.length()>70)return {};
    auto id=value.substring_view(5,value.length()-6);
    for(size_t i=0;i<id.length();++i){char c=id[i];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='.'))return {};}
    return id;
}
struct SvgGradientStop { float offset; u32 color; };
struct SvgLinearGradient { StringView id; float x1=0,y1=0,x2=1,y2=0; bool user_space=false; SvgGradientStop stops[8]{}; size_t count=0; };
struct SvgSymbolPath { StringView data; StringView fill; float opacity=1; };
static Optional<float> svg_gradient_offset(StringView value)
{
    bool percent=value.ends_with("%"sv);if(percent)value=value.substring_view(0,value.length()-1);
    size_t i=0;auto number=svg_number(value,i);if(!number.has_value()||i!=value.length())return {};
    float offset=percent?number.value()/100.0f:number.value();if(offset<0||offset>1)return {};return offset;
}
static Optional<float> svg_gradient_coordinate(StringView value,bool user_space)
{
    if(value.ends_with("%"sv)){if(user_space)return {};auto offset=svg_gradient_offset(value);return offset;}
    size_t i=0;auto number=svg_number(value,i);if(!number.has_value()||i!=value.length()||(!user_space&&(number.value()<0||number.value()>1))||number.value()<-4096||number.value()>4096)return {};return number;
}
static Optional<u32> svg_gradient_color(SvgLinearGradient const& gradient,float x,float y,float source_width,float source_height)
{
    if(gradient.count<2)return {};
    float x1=gradient.user_space?gradient.x1/source_width:gradient.x1,y1=gradient.user_space?gradient.y1/source_height:gradient.y1;
    float x2=gradient.user_space?gradient.x2/source_width:gradient.x2,y2=gradient.user_space?gradient.y2/source_height:gradient.y2;
    float dx=x2-x1,dy=y2-y1,length=dx*dx+dy*dy;if(length<0.000001f)return {};
    float t=((x-x1)*dx+(y-y1)*dy)/length;t=max(0.0f,min(1.0f,t));
    size_t upper=1;while(upper<gradient.count&&t>gradient.stops[upper].offset)++upper;if(upper==gradient.count)return gradient.stops[gradient.count-1].color;
    auto const& a=gradient.stops[upper-1];auto const& b=gradient.stops[upper];float span=b.offset-a.offset,amount=span<=0?1.0f:(t-a.offset)/span;
    u32 result=0;for(unsigned shift:{24u,16u,8u,0u}){float av=float((a.color>>shift)&255),bv=float((b.color>>shift)&255);u32 channel=u32(max(0.0f,min(255.0f,av+(bv-av)*amount+0.5f)));result|=channel<<shift;}return result;
}
static Optional<StringView> svg_gradient_reference(StringView tag)
{
    auto style=svg_attribute(tag,"style"sv);
    if(style.has_value()){
        auto declaration=style.value();size_t i=0;while(i<declaration.length()&&(declaration[i]==' '||declaration[i]==9||declaration[i]==13||declaration[i]==10))++i;
        if(!declaration.substring_view(i).starts_with("fill:"sv))return {};i+=5;while(i<declaration.length()&&(declaration[i]==' '||declaration[i]==9||declaration[i]==13||declaration[i]==10))++i;
        size_t end=declaration.length();while(end>i&&(declaration[end-1]==' '||declaration[end-1]==9||declaration[end-1]==13||declaration[end-1]==10))--end;return svg_local_paint_id(declaration.substring_view(i,end-i));
    }
    auto fill=svg_attribute(tag,"fill"sv);if(!fill.has_value())return {};return svg_local_paint_id(fill.value());
}
static bool svg_has_url_paint(StringView tag)
{
    auto style=svg_attribute(tag,"style"sv);if(style.has_value()&&style->find("url("sv).has_value())return true;
    auto fill=svg_attribute(tag,"fill"sv);return fill.has_value()&&fill->find("url("sv).has_value();
}
static Optional<u32> svg_color(StringView tag)
{
    auto value=svg_attribute(tag,"style"sv);
    if(value.has_value()){
        auto declaration=value.value();size_t i=0;
        while(i<declaration.length()&&(declaration[i]==' '||declaration[i]==9||declaration[i]==13||declaration[i]==10))++i;
        if(!declaration.substring_view(i).starts_with("fill:"sv))return {};
        i+=5;while(i<declaration.length()&&(declaration[i]==' '||declaration[i]==9||declaration[i]==13||declaration[i]==10))++i;
        auto end=declaration.length();while(end>i&&(declaration[end-1]==' '||declaration[end-1]==9||declaration[end-1]==13||declaration[end-1]==10))--end;
        value=declaration.substring_view(i,end-i);
    }else value=svg_attribute(tag,"fill"sv);
    if(!value.has_value())return {};
    return svg_color_value(value.value());
}
static Optional<u32> svg_stroke_color(StringView tag)
{
    auto value=svg_attribute(tag,"stroke"sv);if(!value.has_value())return {};
    return svg_color_value(value.value());
}
static bool svg_tag_boundary(StringView tag,size_t offset)
{
    if(offset>=tag.length())return false;char c=tag[offset];return c==' '||c==9||c==13||c==10||c=='/'||c=='>';
}
static bool svg_attributes_allowed(StringView tag,StringView element,Array<StringView,12> allowed)
{
    if(!tag.starts_with("<"sv)||!tag.substring_view(1).starts_with(element)||!svg_tag_boundary(tag,element.length()+1))return false;
    size_t i=element.length()+1;
    while(i<tag.length()){
        while(i<tag.length()&&(tag[i]==' '||tag[i]==9||tag[i]==13||tag[i]==10))++i;
        if(i>=tag.length())return false;
        if(tag[i]=='>')return i+1==tag.length();
        if(tag[i]=='/')return i+2==tag.length()&&tag[i+1]=='>';
        size_t start=i;while(i<tag.length()&&((tag[i]>='a'&&tag[i]<='z')||(tag[i]>='A'&&tag[i]<='Z')||tag[i]=='-'||tag[i]==':'||tag[i]>='0'&&tag[i]<='9'))++i;
        if(i==start)return false;auto name=tag.substring_view(start,i-start);bool known=false;for(auto item:allowed)if(!item.is_empty()&&item==name)known=true;if(!known)return false;
        while(i<tag.length()&&(tag[i]==' '||tag[i]==9||tag[i]==13||tag[i]==10))++i;
        if(i>=tag.length()||tag[i++]!='=')return false;
        while(i<tag.length()&&(tag[i]==' '||tag[i]==9||tag[i]==13||tag[i]==10))++i;
        if(i>=tag.length()||(tag[i]!=39&&tag[i]!=34))return false;char quote=tag[i++];auto end=tag.find(quote,i);if(!end.has_value())return false;i=end.value()+1;
    }
    return false;
}
static Optional<SvgLinearGradient> svg_parse_linear_gradient(StringView text,size_t start,size_t defs_end)
{
    auto tag_end=text.find('>',start);if(!tag_end.has_value()||tag_end.value()>=defs_end)return {};
    auto tag=text.substring_view(start,tag_end.value()-start+1);
    if(!svg_attributes_allowed(tag,"linearGradient"sv,{"id"sv,"x1"sv,"y1"sv,"x2"sv,"y2"sv,"gradientUnits"sv,{},{},{},{},{},{}})||tag.ends_with("/>"sv))return {};
    SvgLinearGradient gradient;auto id=svg_attribute(tag,"id"sv);if(!id.has_value()||id->is_empty()||id->length()>64)return {};gradient.id=id.value();
    auto units=svg_attribute(tag,"gradientUnits"sv);if(units.has_value()&&units.value()!="objectBoundingBox"sv&&units.value()!="userSpaceOnUse"sv)return {};gradient.user_space=units.has_value()&&units.value()=="userSpaceOnUse"sv;
    if(auto value=svg_attribute(tag,"x1"sv);value.has_value()){auto n=svg_gradient_coordinate(value.value(),gradient.user_space);if(!n.has_value())return {};gradient.x1=n.value();}
    if(auto value=svg_attribute(tag,"y1"sv);value.has_value()){auto n=svg_gradient_coordinate(value.value(),gradient.user_space);if(!n.has_value())return {};gradient.y1=n.value();}
    if(auto value=svg_attribute(tag,"x2"sv);value.has_value()){auto n=svg_gradient_coordinate(value.value(),gradient.user_space);if(!n.has_value())return {};gradient.x2=n.value();}
    if(auto value=svg_attribute(tag,"y2"sv);value.has_value()){auto n=svg_gradient_coordinate(value.value(),gradient.user_space);if(!n.has_value())return {};gradient.y2=n.value();}
    if(gradient.user_space&&(!svg_attribute(tag,"x1"sv).has_value()||!svg_attribute(tag,"y1"sv).has_value()||!svg_attribute(tag,"x2"sv).has_value()||!svg_attribute(tag,"y2"sv).has_value()))return {};
    auto close=text.find("</linearGradient>"sv,tag_end.value()+1);if(!close.has_value()||close.value()>=defs_end)return {};
    size_t cursor=tag_end.value()+1;float previous=0;bool first=true;
    while(cursor<close.value()){
        while(cursor<close.value()&&(text[cursor]==' '||text[cursor]==9||text[cursor]==13||text[cursor]==10))++cursor;
        if(cursor==close.value())break;
        if(!text.substring_view(cursor,close.value()-cursor).starts_with("<stop"sv))return {};
        auto stop_end=text.find('>',cursor);if(!stop_end.has_value()||stop_end.value()>=close.value())return {};
        auto stop=text.substring_view(cursor,stop_end.value()-cursor+1);
        if(!svg_attributes_allowed(stop,"stop"sv,{"offset"sv,"stop-color"sv,"stop-opacity"sv,{},{},{},{},{},{},{},{},{}})||!stop.ends_with("/>"sv))return {};
        if(gradient.count==8)return {};auto offset_text=svg_attribute(stop,"offset"sv);auto color_text=svg_attribute(stop,"stop-color"sv);
        if(!offset_text.has_value()||!color_text.has_value())return {};auto offset=svg_gradient_offset(offset_text.value());auto color=svg_color_value(color_text.value());
        if(!offset.has_value()||!color.has_value()||(!first&&offset.value()<previous))return {};
        if(auto opacity_text=svg_attribute(stop,"stop-opacity"sv);opacity_text.has_value()){
            size_t i=0;auto opacity=svg_number(opacity_text.value(),i);if(!opacity.has_value()||i!=opacity_text->length()||opacity.value()<0||opacity.value()>1)return {};
            u32 alpha=u32(float(color.value()>>24)*opacity.value()+0.5f);color=(color.value()&0x00ffffffu)|(alpha<<24);
        }
        gradient.stops[gradient.count++]={offset.value(),color.value()};previous=offset.value();first=false;cursor=stop_end.value()+1;
    }
    auto gradient_close=text.find('>',close.value());if(!gradient_close.has_value()||gradient_close.value()>=defs_end)return {};
    return gradient;
}
static u32 svg_composite(u32 destination,u32 source,u32 mask_alpha)
{
    u32 sa=((source>>24)*mask_alpha+127)/255;if(!sa)return destination;
    u32 da=destination>>24,inverse=255-sa,oa=sa+(da*inverse+127)/255;
    u32 sr=(source>>16)&255,sg=(source>>8)&255,sb=source&255,dr=(destination>>16)&255,dg=(destination>>8)&255,db=destination&255;
    u32 pr=(sr*sa+127)/255+(dr*da*inverse+32512)/65025,pg=(sg*sa+127)/255+(dg*da*inverse+32512)/65025,pb=(sb*sa+127)/255+(db*da*inverse+32512)/65025;
    u32 r=min(255u,(pr*255+oa/2)/oa),g=min(255u,(pg*255+oa/2)/oa),b=min(255u,(pb*255+oa/2)/oa);return (oa<<24)|(r<<16)|(g<<8)|b;
}
extern "C" bool native_svg_rasterize_path(char const*,size_t,u32,u32,u32,float,float,float,float,float,float,u8*,size_t,bool,float);
static GC::Ptr<HTML::DecodedImageData> decode_svg(JS::Realm& realm,ReadonlyBytes bytes)
{
    auto fail=[]()->GC::Ptr<HTML::DecodedImageData>{return {};};
    if(bytes.is_empty()||bytes.size()>65536){printf("IMAGE|LIMIT|svg-encoded-bytes\n");return fail();}
    StringView text(reinterpret_cast<char const*>(bytes.data()),bytes.size());
    for(auto forbidden:{"<!DOCTYPE"sv,"<!ENTITY"sv,"<script"sv,"onload"sv,"onclick"sv,"onerror"sv})if(text.find(forbidden).has_value()){printf("IMAGE|ERROR|svg-active-or-external\n");return fail();}
    size_t prefix=0;while(prefix<text.length()&&(text[prefix]==' '||text[prefix]==9||text[prefix]==13||text[prefix]==10))++prefix;
    if (text.substring_view(prefix).starts_with("<?xml "sv)) {
        auto end = text.find("?>"sv, prefix);
        if (!end.has_value() || end.value() - prefix > 128)
            return fail();
        prefix = end.value() + 2;
        while (prefix < text.length() && (text[prefix] == ' ' || text[prefix] == 9 || text[prefix] == 13 || text[prefix] == 10))
            ++prefix;
    }
    auto root_start=text.find("<svg"sv);if(!root_start.has_value()||root_start.value()!=prefix||!svg_tag_boundary(text,root_start.value()+4))return fail();
    auto root_end=text.find('>',root_start.value());if(!root_end.has_value())return fail();
    auto root=text.substring_view(root_start.value(),root_end.value()-root_start.value()+1);
    if(!svg_attributes_allowed(root,"svg"sv,{"xmlns"sv,"xmlns:xlink"sv,"width"sv,"height"sv,"viewBox"sv,"id"sv,"x"sv,"y"sv,"version"sv,"xml:space"sv,"style"sv,"fill"sv})){printf("IMAGE|ERROR|svg-unsupported-attribute|root\n");return fail();}
    auto view_box=svg_view_box(root);auto source_width=svg_integer(root,"width"sv),source_height=svg_integer(root,"height"sv);
    if((source_width.has_value()&&source_width.value()==0)||(source_height.has_value()&&source_height.value()==0))return fail();
    if((!source_width.has_value()||!source_height.has_value())&&!view_box.has_value()){printf("IMAGE|LIMIT|svg-raster-size\n");return fail();}
    float min_x=view_box.has_value()?view_box->x:0,min_y=view_box.has_value()?view_box->y:0;
    float source_w=view_box.has_value()?view_box->width:float(source_width.value()),source_h=view_box.has_value()?view_box->height:float(source_height.value());
    float scale=min(128.0f/source_w,128.0f/source_h);u32 width=source_width.has_value()?min(128u,source_width.value()):max(1u,unsigned(source_w*scale+0.5f));u32 height=source_height.has_value()?min(128u,source_height.value()):max(1u,unsigned(source_h*scale+0.5f));
    float fit_scale=min(float(width)/source_w,float(height)/source_h);float offset_x=(float(width)-source_w*fit_scale)/2.0f,offset_y=(float(height)-source_h*fit_scale)/2.0f;
    size_t byte_count=size_t(width)*height*4;
    if(byte_count>2*1024*1024-live_bytes){printf("IMAGE|LIMIT|decoded-bytes\n");return fail();}
    auto allocation=ByteBuffer::create_uninitialized(byte_count);if(allocation.is_error())return fail();
    auto pixels=allocation.release_value();__builtin_memset(pixels.data(),0,byte_count);
    auto defs_start=text.find("<defs>"sv);Optional<size_t> defs_end;
    if(defs_start.has_value()){
        if(defs_start.value()<root_end.value()||text.find("<defs>"sv,defs_start.value()+6).has_value())return fail();
        auto end=text.find("</defs>"sv,defs_start.value()+6);if(!end.has_value())return fail();defs_end=end.value()+7;
    }
    SvgLinearGradient gradients[8]{};size_t gradient_count=0;SvgSymbolPath symbol_paths[8]{};size_t symbol_path_count=0;StringView symbol_id;Optional<SvgViewBox> symbol_view_box;bool has_symbol=false;
    if(defs_start.has_value()){
        size_t scan=defs_start.value()+6,limit=defs_end.value()-7;
        while(scan<limit){while(scan<limit&&(text[scan]==' '||text[scan]==9||text[scan]==13||text[scan]==10))++scan;if(scan==limit)break;
            if(text.substring_view(scan,limit-scan).starts_with("<linearGradient"sv)){
                if(gradient_count==8){printf("IMAGE|LIMIT|svg-gradient-count-limit\n");return fail();}auto parsed=svg_parse_linear_gradient(text,scan,limit);if(!parsed.has_value())return fail();
                for(size_t i=0;i<gradient_count;++i)if(gradients[i].id==parsed->id)return fail();gradients[gradient_count++]=parsed.value();auto close=text.find("</linearGradient>"sv,scan);if(!close.has_value())return fail();auto end=text.find('>',close.value());if(!end.has_value())return fail();scan=end.value()+1;
            }else if(text.substring_view(scan,limit-scan).starts_with("<symbol"sv)){
                if(has_symbol)return fail();auto symbol_tag_end=text.find('>',scan);if(!symbol_tag_end.has_value()||symbol_tag_end.value()>=limit)return fail();auto symbol_tag=text.substring_view(scan,symbol_tag_end.value()-scan+1);
                if(!svg_attributes_allowed(symbol_tag,"symbol"sv,{"id"sv,"viewBox"sv,"data-name"sv,{},{},{},{},{},{},{},{},{}}))return fail();
                auto id=svg_attribute(symbol_tag,"id"sv);symbol_view_box=svg_view_box(symbol_tag);if(!id.has_value()||!symbol_view_box.has_value()||id->is_empty()||id->length()>64)return fail();symbol_id=id.value();
                auto close=text.find("</symbol>"sv,symbol_tag_end.value()+1);if(!close.has_value()||close.value()>=limit)return fail();size_t path_scan=symbol_tag_end.value()+1;
                while(path_scan<close.value()){while(path_scan<close.value()&&(text[path_scan]==' '||text[path_scan]==9||text[path_scan]==13||text[path_scan]==10))++path_scan;if(path_scan==close.value())break;
                    if(!text.substring_view(path_scan,close.value()-path_scan).starts_with("<path"sv)||symbol_path_count==8){printf("IMAGE|LIMIT|svg-symbol-path-limit\n");return fail();}auto path_end=text.find('>',path_scan);if(!path_end.has_value()||path_end.value()>=close.value())return fail();auto path_tag=text.substring_view(path_scan,path_end.value()-path_scan+1);
                    if(!svg_attributes_allowed(path_tag,"path"sv,{"d"sv,"fill"sv,"opacity"sv,{},{},{},{},{},{},{},{},{}})||!path_tag.ends_with("/>"sv))return fail();auto d=svg_attribute(path_tag,"d"sv);auto fill=svg_attribute(path_tag,"fill"sv);if(!d.has_value()||d->is_empty()||!fill.has_value()||!svg_local_paint_id(fill.value()).has_value())return fail();float opacity=1;if(auto opacity_text=svg_attribute(path_tag,"opacity"sv);opacity_text.has_value()){size_t oi=0;auto value=svg_number(opacity_text.value(),oi);if(!value.has_value()||oi!=opacity_text->length()||value.value()<0||value.value()>1)return fail();opacity=value.value();}symbol_paths[symbol_path_count++]={d.value(),fill.value(),opacity};path_scan=path_end.value()+1;
                }
                has_symbol=true;scan=close.value()+9;
            }
            else return fail();
        }
    }
    auto find_gradient=[&](StringView id)->Optional<size_t>{for(size_t i=0;i<gradient_count;++i)if(gradients[i].id==id)return i;return {};};
    auto render_path=[&](StringView path_data,Optional<u32> path_color,Optional<size_t> path_gradient,Optional<u32> path_stroke,float stroke_width,float translate_x,float translate_y,float opacity)->bool{
        if(path_data.is_empty()||(!path_color.has_value()&&!path_gradient.has_value()&&!path_stroke.has_value()))return false;
        auto render_mask=[&](u32 paint,bool stroke)->bool{
            auto raster=ByteBuffer::create_uninitialized(byte_count);if(raster.is_error())return false;auto rgba=raster.release_value();
            if(!native_svg_rasterize_path(path_data.characters_without_null_termination(),path_data.length(),width,height,paint,min_x-translate_x,min_y-translate_y,fit_scale,fit_scale,offset_x,offset_y,reinterpret_cast<u8*>(rgba.data()),rgba.size(),stroke,stroke_width))return false;
            auto* source=reinterpret_cast<u8 const*>(rgba.data());unsigned min_col=width,min_row=height,max_col=0,max_row=0;
            if(path_gradient.has_value()&&!stroke)for(unsigned row=0;row<height;++row)for(unsigned col=0;col<width;++col)if(source[(size_t(row)*width+col)*4+3]){min_col=min(min_col,col);min_row=min(min_row,row);max_col=max(max_col,col);max_row=max(max_row,row);}
            auto* out=reinterpret_cast<u32*>(pixels.data());u32 covered=0;
            for(size_t pixel=0;pixel<byte_count/4;++pixel){u32 alpha=source[pixel*4+3];if(!alpha)continue;++covered;u32 color=paint;
                if(path_gradient.has_value()&&!stroke){unsigned col=unsigned(pixel%width),row=unsigned(pixel/width);float gx=max_col==min_col?0.5f:float(col-min_col)/float(max_col-min_col),gy=max_row==min_row?0.5f:float(row-min_row)/float(max_row-min_row);if(gradients[path_gradient.value()].user_space){gx=(min_x+(float(col)-offset_x)/fit_scale)/source_w;gy=(min_y+(float(row)-offset_y)/fit_scale)/source_h;}auto sampled=svg_gradient_color(gradients[path_gradient.value()],gx,gy,source_w,source_h);if(!sampled.has_value())return false;color=sampled.value();}
                out[pixel]=svg_composite(out[pixel],color,u32(float(alpha)*opacity+0.5f));
            }
            if(stroke)printf("IMAGE|PATH-COVERAGE|paint=stroke|pixels=%u\n",covered);
            return true;
        };
        // `fill="none"` is represented by a present but zero-valued paint.
        // Do not ask the fill rasterizer to render an open path in that case:
        // the stroke pass below is valid and must still be allowed to run.
        if((path_gradient.has_value()||(path_color.has_value()&&path_color.value()!=0))&&!render_mask(path_gradient.has_value()?0xffffffffu:path_color.value(),false))return false;
        return !path_stroke.has_value()||render_mask(path_stroke.value(),true);
    };
    size_t cursor=root_end.value()+1;unsigned shapes=0,group_depth=0;bool closed=false;bool skipped_defs=false;bool symbol_used=false;u32 group_fill[32]{};bool group_has_fill[32]{};Optional<u32> inherited_fill=0xff000000u;StringView stylesheet_class;Optional<u32> stylesheet_fill;
    while(cursor<text.length()){
        auto next=text.find('<',cursor);if(!next.has_value())break;
        for(size_t i=cursor;i<next.value();++i)if(text[i]!=' '&&text[i]!=9&&text[i]!=13&&text[i]!=10)return fail();
        auto tag_end=text.find('>',next.value());if(!tag_end.has_value())return fail();
        auto tag=text.substring_view(next.value(),tag_end.value()-next.value()+1);
        if(tag=="</svg>"sv){cursor=tag_end.value()+1;closed=true;break;}
        if (tag == "<title>"sv) {
            // Static image titles carry no paint instructions. Accept text
            // only, with no child markup or entity expansion.
            auto closing_tag = text.find('<', tag_end.value() + 1);
            if (!closing_tag.has_value() || closing_tag.value() - tag_end.value() > 1025
                || !text.substring_view(closing_tag.value()).starts_with("</title>"sv))
                return fail();
            cursor = closing_tag.value() + "</title>"sv.length();
            continue;
        }
        if(tag=="<defs>"sv){if(!defs_end.has_value()||skipped_defs||next.value()!=defs_start.value())return fail();skipped_defs=true;cursor=defs_end.value();continue;}
        if(tag=="<defs/>"sv||tag=="<defs />"sv){return fail();}
        if(tag=="</g>"sv){if(group_depth==0)return fail();--group_depth;inherited_fill=group_has_fill[group_depth]?Optional<u32>(group_fill[group_depth]):Optional<u32>{};cursor=tag_end.value()+1;continue;}
        if(tag=="<style>"sv){
            if(stylesheet_fill.has_value())return fail();auto style_end=text.find("</style>"sv,tag_end.value()+1);if(!style_end.has_value())return fail();
            auto rule=text.substring_view(tag_end.value()+1,style_end.value()-(tag_end.value()+1));size_t i=0;
            while(i<rule.length()&&(rule[i]==' '||rule[i]==9||rule[i]==13||rule[i]==10))++i;
            if(i>=rule.length()||rule[i++]!='.')return fail();size_t class_start=i;
            while(i<rule.length()&&((rule[i]>='a'&&rule[i]<='z')||(rule[i]>='A'&&rule[i]<='Z')||(rule[i]>='0'&&rule[i]<='9')||rule[i]=='_'||rule[i]=='-'))++i;
            if(i==class_start)return fail();stylesheet_class=rule.substring_view(class_start,i-class_start);
            while(i<rule.length()&&(rule[i]==' '||rule[i]==9||rule[i]==13||rule[i]==10))++i;if(i>=rule.length()||rule[i++]!='{')return fail();
            while(i<rule.length()&&(rule[i]==' '||rule[i]==9||rule[i]==13||rule[i]==10))++i;if(!rule.substring_view(i).starts_with("fill:"sv))return fail();i+=5;
            while(i<rule.length()&&(rule[i]==' '||rule[i]==9||rule[i]==13||rule[i]==10))++i;size_t color_start=i;
            while(i<rule.length()&&rule[i]!='}'&&rule[i]!=' '&&rule[i]!=9&&rule[i]!=13&&rule[i]!=10)++i;
            stylesheet_fill=svg_color_value(rule.substring_view(color_start,i-color_start));if(!stylesheet_fill.has_value())return fail();
            while(i<rule.length()&&(rule[i]==' '||rule[i]==9||rule[i]==13||rule[i]==10))++i;if(i>=rule.length()||rule[i++]!='}')return fail();
            while(i<rule.length()&&(rule[i]==' '||rule[i]==9||rule[i]==13||rule[i]==10))++i;if(i!=rule.length())return fail();
            cursor=style_end.value()+8;continue;
        }
        if(tag.starts_with("<g"sv)&&svg_tag_boundary(tag,2)){
            if(group_depth==32||!svg_attributes_allowed(tag,"g"sv,{"fill"sv,"style"sv,{},{},{},{},{},{},{},{},{}})){printf("IMAGE|ERROR|svg-unsupported-attribute|group\n");return fail();}
            group_has_fill[group_depth]=inherited_fill.has_value();group_fill[group_depth]=inherited_fill.value_or(0);
            if(auto color=svg_color(tag);color.has_value())inherited_fill=color;
            else if(svg_attribute(tag,"fill"sv).has_value()||svg_attribute(tag,"style"sv).has_value())return fail();
            if(tag.substring_view(0,tag.length()-1).ends_with("/"sv))
                inherited_fill=group_has_fill[group_depth]?Optional<u32>(group_fill[group_depth]):Optional<u32>{};
            else
                ++group_depth;
            cursor=tag_end.value()+1;continue;
        }
        if(tag.starts_with("<use"sv)&&svg_tag_boundary(tag,4)){
            if(symbol_used)return fail();
            if(!svg_attributes_allowed(tag,"use"sv,{"data-name"sv,"width"sv,"height"sv,"transform"sv,"xlink:href"sv,{},{},{},{},{},{},{}})){printf("IMAGE|ERROR|svg-unsupported-attribute|use\n");return fail();}
            auto href=svg_attribute(tag,"xlink:href"sv);auto use_width=svg_float_attribute(tag,"width"sv),use_height=svg_float_attribute(tag,"height"sv);
            if(!has_symbol||!href.has_value()||href->length()!=symbol_id.length()+1||href.value()[0]!='#'||href->substring_view(1)!=symbol_id||!use_width.has_value()||!use_height.has_value()||fabsf(use_width.value()-symbol_view_box->width)>0.01f||fabsf(use_height.value()-symbol_view_box->height)>0.01f){printf("IMAGE|ERROR|svg-symbol-use-reference\n");return fail();}
            float translate_x=0,translate_y=0;auto transform=svg_attribute(tag,"transform"sv);
            if(transform.has_value()){
                auto value=transform.value();if(!value.starts_with("translate("sv)||!value.ends_with(")"sv))return fail();auto args=value.substring_view(10,value.length()-11);size_t i=0;auto tx=svg_number(args,i);if(!tx.has_value())return fail();while(i<args.length()&&(args[i]==' '||args[i]==9||args[i]==','))++i;auto ty=svg_number(args,i);if(!ty.has_value())return fail();while(i<args.length()&&(args[i]==' '||args[i]==9))++i;if(i!=args.length())return fail();translate_x=tx.value();translate_y=ty.value();
            }
            for(size_t i=0;i<symbol_path_count;++i){auto id=svg_local_paint_id(symbol_paths[i].fill);if(!id.has_value())return fail();auto index=find_gradient(id.value());if(!index.has_value()||++shapes>32||!render_path(symbol_paths[i].data,{},index,{},1.0f,translate_x,translate_y,symbol_paths[i].opacity)){printf("IMAGE|ERROR|svg-symbol-render\n");return fail();}}
            symbol_used=true;cursor=tag_end.value()+1;continue;
        }
        if(++shapes>32)return fail();
        bool is_rect=tag.starts_with("<rect"sv)&&svg_tag_boundary(tag,5),is_path=tag.starts_with("<path"sv)&&svg_tag_boundary(tag,5);
        bool is_circle=tag.starts_with("<circle"sv)&&svg_tag_boundary(tag,7);
        if((!is_rect&&!is_path&&!is_circle)||(is_circle&&!svg_attributes_allowed(tag,"circle"sv,{"cx"sv,"cy"sv,"r"sv,"fill"sv,{},{},{},{},{},{},{},{}}))||(is_rect&&!svg_attributes_allowed(tag,"rect"sv,{"x"sv,"y"sv,"width"sv,"height"sv,"fill"sv,"style"sv,"class"sv,{},{},{},{},{}}))||(is_path&&!svg_attributes_allowed(tag,"path"sv,{"d"sv,"fill"sv,"style"sv,"class"sv,"stroke"sv,"stroke-width"sv,{},{},{},{},{}}))){printf("IMAGE|ERROR|svg-unsupported-attribute|shape\n");return fail();}
        auto gradient_id=svg_gradient_reference(tag);Optional<size_t> gradient_index;bool uses_gradient=false;
        if(gradient_id.has_value()){
            gradient_index=find_gradient(gradient_id.value());if(!gradient_index.has_value())return fail();uses_gradient=true;
        }
        if(!gradient_id.has_value()&&svg_has_url_paint(tag)){printf("IMAGE|ERROR|svg-external-or-unknown-paint-reference\n");return fail();}
        auto color=uses_gradient?Optional<u32>{}:svg_color(tag);
        if(!svg_attribute(tag,"style"sv).has_value()&&stylesheet_fill.has_value()&&svg_attribute(tag,"class"sv).value_or({})==stylesheet_class)color=stylesheet_fill;
        if(svg_attribute(tag,"style"sv).has_value()&&!color.has_value())return fail();
        if(!uses_gradient&&!color.has_value()){auto explicit_fill=svg_attribute(tag,"fill"sv);if(explicit_fill.has_value()&&explicit_fill.value()=="none"sv)color=0u;else color=inherited_fill;}
        Optional<u32> stroke_color;float stroke_width=1.0f;
        if(is_path){stroke_color=svg_stroke_color(tag);if(auto value=svg_attribute(tag,"stroke-width"sv);value.has_value()){auto parsed=svg_float_attribute(tag,"stroke-width"sv);if(!parsed.has_value()||parsed.value()<=0||parsed.value()>64)return fail();stroke_width=parsed.value();}}
        if(!uses_gradient&&!color.has_value()&&!stroke_color.has_value())return fail();
        auto* out=reinterpret_cast<u32*>(pixels.data());
        if(is_rect){
            auto x=svg_integer(tag,"x"sv),y=svg_integer(tag,"y"sv),w=svg_integer(tag,"width"sv),h=svg_integer(tag,"height"sv);
            if(!x.has_value()||!y.has_value()||!w.has_value()||!h.has_value()||w.value()==0||h.value()==0)return fail();
            float mapped_left=(float(x.value())-min_x)*fit_scale+offset_x,mapped_top=(float(y.value())-min_y)*fit_scale+offset_y;
            float mapped_right=(float(x.value()+min(w.value(),100000u))-min_x)*fit_scale+offset_x,mapped_bottom=(float(y.value()+min(h.value(),100000u))-min_y)*fit_scale+offset_y;
            unsigned left=min(width,unsigned(max(0.0f,mapped_left))),top=min(height,unsigned(max(0.0f,mapped_top)));
            unsigned right=min(width,unsigned(max(0.0f,mapped_right+0.999f))),bottom=min(height,unsigned(max(0.0f,mapped_bottom+0.999f)));
            for(unsigned row=top;row<bottom;++row)for(unsigned col=left;col<right;++col){
                if(uses_gradient){float gx=right==left?0.5f:float(col-left)/float(right-left),gy=bottom==top?0.5f:float(row-top)/float(bottom-top);if(gradients[gradient_index.value()].user_space){gx=(min_x+(float(col)-offset_x)/fit_scale)/source_w;gy=(min_y+(float(row)-offset_y)/fit_scale)/source_h;}auto gradient_color=svg_gradient_color(gradients[gradient_index.value()],gx,gy,source_w,source_h);if(!gradient_color.has_value())return fail();out[size_t(row)*width+col]=svg_composite(out[size_t(row)*width+col],gradient_color.value(),255);}
                else out[size_t(row)*width+col]=color.value();
            }
        }else if(is_circle){
            auto cx=svg_float_attribute(tag,"cx"sv),cy=svg_float_attribute(tag,"cy"sv),r=svg_float_attribute(tag,"r"sv);
            if(!cx.has_value()||!cy.has_value()||!r.has_value()||r.value()<=0||!color.has_value())return fail();
            auto center_x=(cx.value()-min_x)*fit_scale+offset_x,center_y=(cy.value()-min_y)*fit_scale+offset_y;
            auto radius=r.value()*fit_scale;
            for(unsigned row=0;row<height;++row)for(unsigned col=0;col<width;++col){
                unsigned coverage=0;
                for(float dy:{0.25f,0.75f})for(float dx:{0.25f,0.75f}){
                    auto x=float(col)+dx-center_x,y=float(row)+dy-center_y;
                    if(x*x+y*y<=radius*radius)++coverage;
                }
                auto i=size_t(row)*width+col;
                out[i]=svg_composite(out[i],color.value(),coverage*255/4);
            }
        }else if(is_path){
            auto path=svg_attribute(tag,"d"sv);if(!path.has_value()||!render_path(path.value(),color,gradient_index,stroke_color,stroke_width,0,0,1))return fail();
        }else{printf("IMAGE|ERROR|svg-unsupported\n");return fail();}
        cursor=tag_end.value()+1;
    }
    if(!closed||group_depth!=0)return fail();
    for(size_t i=cursor;i<text.length();++i)if(text[i]!=' '&&text[i]!=9&&text[i]!=13&&text[i]!=10)return fail();
    auto cell=realm.heap().allocate<Pixels>(move(pixels),width,height);
    decoded.remove_all_matching([](auto const& p){return !p;});decoded.append(GC::Weak<Pixels>(cell));
    if(gradient_count){printf("IMAGE|GRADIENT|count=%zu|stops=%zu\n",gradient_count,gradients[0].count);printf("IMAGE|GRADIENT|stops=%zu\n",gradients[0].count);}
    printf("IMAGE|DECODE|mime=image/svg+xml|width=%u|height=%u|live=%zu\n",width,height,live_bytes);
    return cell;
}
'''
    marker = 'GC::Ptr<HTML::DecodedImageData> decode(JS::Realm& realm,StringView mime,ReadonlyBytes bytes){'
    assert source.count(marker) == 1
    source = source.replace(marker, helper + '\n' + marker)
    old = r' if(mime!="image/png"sv && mime!="image/jpeg"sv){printf("IMAGE|ERROR|mime\n");return nullptr;}'
    assert source.count(old) == 1
    source = source.replace(old, ' if(mime=="image/svg+xml"sv)return decode_svg(realm,bytes);\n' + old)
    fetch_old = 'void fetch(HTML::ImageRequest& request,JS::Realm& realm){const_cast<HTML::SharedResourceRequest*>(request.shared_resource_request().ptr())->native_fetch(realm);}'
    assert source.count(fetch_old) == 1
    fetch_new = 'void fetch(HTML::ImageRequest& request,JS::Realm& realm){auto* shared=const_cast<HTML::SharedResourceRequest*>(request.shared_resource_request().ptr());auto url=shared->url().serialize().to_byte_string();printf("IMAGE|FETCH|url=%s\\n",url.characters());shared->native_fetch(realm);}'
    source = source.replace(fetch_old, fetch_new)
    return source
