"""Extend only generated adapters with event-driven input and resource receipts."""
from pathlib import Path
import shutil


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('instrumentation anchor drift: ' + old[:100])
    return text.replace(old, new)


QT_INPUT = r'''
    QJsonArray verifyInputs() {
        QJsonArray tests;
        auto press=[&](QPointF point) {
            QMouseEvent e(QEvent::MouseButtonPress,point,point,Qt::LeftButton,Qt::LeftButton,Qt::NoModifier);
            QCoreApplication::sendEvent(this,&e);
        };
        auto move=[&](QPointF point) {
            QMouseEvent e(QEvent::MouseMove,point,point,Qt::NoButton,Qt::LeftButton,Qt::NoModifier);
            QCoreApplication::sendEvent(this,&e);
        };
        for(size_t index=0;index<paragraphs.size();++index) {
            auto &p=paragraphs[index];
            if(p->rule || p->text.text().isEmpty())continue;
            const bool native=p->native;
            const auto cells=DemoAccess::geometry(p->text)["cells"].toArray();
            QPointF first,last;bool haveFirst=false,haveLast=false;
            auto point=[&](QJsonObject c,bool right) {
                // Independently reconstruct the documented layout -> window transform.
                return QPointF(24+(p->x()+c["x"].toDouble()+(right?c["width"].toDouble()-.01:.01))*zoom,
                    24+offset+(p->y()+c["y"].toDouble()+c["height"].toDouble()/2)*zoom);
            };
            for(auto value:cells) {
                auto c=value.toObject();
                if(c["width"].toDouble()<.02)continue;
                for(bool right:{false,true}) {
                    const int expected=c[(right!=c["rtl"].toBool())?"end":"start"].toInt();
                    QJsonArray allowed;
                    const double edge=c["x"].toDouble()+(right?c["width"].toDouble():0);
                    for(auto otherValue:cells) {
                        auto other=otherValue.toObject();
                        if(qAbs(other["y"].toDouble()-c["y"].toDouble())>.0001)continue;
                        for(bool otherRight:{false,true}) {
                            double otherEdge=other["x"].toDouble()+(otherRight?other["width"].toDouble():0);
                            if(qAbs(edge-otherEdge)<=.0001) {
                                int legal=other[(otherRight!=other["rtl"].toBool())?"end":"start"].toInt();
                                if(!allowed.contains(legal))allowed.append(legal);
                            }
                        }
                    }
                    auto pos=point(c,right);press(pos);
                    tests.append(QJsonObject{{"kind","hit"},{"block",int(index)},
                        {"window",QJsonArray{pos.x(),pos.y()}},{"expected",expected},{"allowed",allowed},
                        {"actual",selectionBlock==int(index)?anchor:-1}});
                    if(expected==0){first=pos;haveFirst=true;}
                    if(expected==p->text.text().size()){last=pos;haveLast=true;}
                }
            }
            for(bool reverse:{false,true}) {
                for(auto &other:paragraphs)selectRange(other->text,0,0);
                if(haveFirst && haveLast) {press(reverse?last:first);move(reverse?first:last);}
                tests.append(QJsonObject{{"kind",reverse?"source-reverse":"source-forward"},
                    {"block",int(index)},{"expected",p->text.text()},
                    {"actual",haveFirst&&haveLast?selectedSource():QString("missing layout endpoint")}});
            }
            selectRange(p->text,0,0);p->native=native;p->invalidate(true);
        }
        selectionBlock=-1;anchor=0;title();update();
        return tests;
    }
'''


NATIVE_CASES = r'''
    json inputCases() {
        json cases=json::array();
        for(size_t index=0;index<blocks.size();++index) {
            auto &b=blocks[index];if(b.rule || b.source.empty())continue;
            json first,last;
            for(size_t pos=0;pos+1<b.mapping.size();++pos) {
                if(b.mapping[pos]==b.mapping[pos+1])continue;
                Paragraph::GlyphInfo glyph{};
                if(!b.paragraph->getGlyphInfoAtUTF16Offset(pos,&glyph) || glyph.fGraphemeLayoutBounds.isEmpty())continue;
                auto range=glyph.fGraphemeClusterTextRange;
                if(range.start!=pos || range.end>=b.mapping.size())continue;
                for(auto box:std::vector<TextBox>{TextBox(glyph.fGraphemeLayoutBounds,glyph.fDirection)}) {
                    if(box.rect.width()<.02)continue;
                    for(bool right:{false,true}) {
                        bool rtl=box.direction==TextDirection::kRtl;
                        int expected=b.mapping[(right!=rtl)?range.end:range.start];
                        json p={{"x",right?box.rect.right()-.01f:box.rect.left()+.01f},
                                {"y",box.rect.centerY()+b.y}};
                        cases.push_back({{"kind","hit"},{"block",index},{"point",p},{"expected",expected}});
                        cases.back()["edge"]={{"x",right?box.rect.right():box.rect.left()},{"y",box.rect.centerY()+b.y}};
                        if(expected==0)first=p;
                        if(expected==int(b.source.size()))last=p;
                    }
                }
            }
            for(bool reverse:{false,true})cases.push_back({{"kind",reverse?"source-reverse":"source-forward"},
                {"block",index},{"begin",reverse?last:first},{"end",reverse?first:last},
                {"expected",utf.to_bytes(b.source)}});
        }
        for(auto &test:cases)if(test["kind"]=="hit") {
            json allowed=json::array();
            for(auto candidate:cases)if(candidate["kind"]=="hit" && candidate["block"]==test["block"] &&
                std::abs(candidate["edge"]["x"].get<float>()-test["edge"]["x"].get<float>())<=.0001 &&
                std::abs(candidate["edge"]["y"].get<float>()-test["edge"]["y"].get<float>())<=.0001)
                allowed.push_back(candidate["expected"]);
            test["allowed"]=allowed;
        }
        return cases;
    }
'''


def generate(source, skia):
    qt = (source / 'qt.cpp').read_text()
    qt = replace(qt, '#include <QMouseEvent>', '#include <QMouseEvent>\n#include <QMutex>\n#include <QMutexLocker>\n#include <atomic>')
    qt = replace(qt, 'static QElapsedTimer elapsed;',
                 'static QElapsedTimer elapsed;\nstatic std::atomic<quint64> resourceGeneration{0};')
    qt = replace(qt, '            ++nodes;', '            ++nodes;++resourceGeneration;')
    qt = replace(qt, '        ++paints; ++uploads;', '        ++paints; ++uploads; ++resourceGeneration;')
    qt = replace(qt, '    QImage before;', '''
    QMutex identityMutex;
    QJsonObject graphicsIdentity;
    auto identityConnection=QObject::connect(&window,&QQuickWindow::afterRendering,&window,[&] {
        auto *ri=window.rendererInterface();
        auto context=ri->getResource(&window,QSGRendererInterface::RhiResource);
        auto device=ri->getResource(&window,ri->graphicsApi()==QSGRendererInterface::OpenGL?
            QSGRendererInterface::OpenGLContextResource:QSGRendererInterface::DeviceResource);
        quintptr nativeDevice=ri->graphicsApi()==QSGRendererInterface::Vulkan && device?
            quintptr(*static_cast<VkDevice*>(device)):quintptr(device);
        QMutexLocker lock(&identityMutex);
        graphicsIdentity={{"context",QString::number(quintptr(context))},
                          {"device",QString::number(nativeDevice)}};
    },Qt::DirectConnection);
    QImage before;''')
    qt = replace(qt, '    const int result=app.exec();', '''
    const int result=app.exec();
    QObject::disconnect(identityConnection);
    { QMutexLocker lock(&identityMutex); }''')
    qt = replace(qt, '    void studyCheck(QString checkpoint) {', QT_INPUT + '\n    void studyCheck(QString checkpoint) {')
    qt = replace(qt, '            if(command.startsWith("checkpoint ")) {', '''
            if(command.startsWith("inputs ")) {
                auto tests=window.verifyInputs();
                record({{"stage","input-check"},{"id",QString::fromUtf8(command.mid(7))},
                    {"generation",mappingGeneration},{"tests",tests}});
            }
            if(command=="exercise") { phase=1;exercise=true;window.update(); }
            if(command.startsWith("checkpoint ")) {''')
    qt = replace(qt, '    int phase=0,frames=0,motionFrame=0;', '    bool exercise=false;\n    int phase=0,frames=0,motionFrame=0;')
    qt = qt.replace('if(interactive)return;', 'if(interactive && !exercise)return;')
    # Automatic fresh interaction phase finishes without destroying the persistent client.
    qt = replace(qt, '                record({{"stage","selected-source"},{"source",window.selectedSource()}});', '''
                record({{"stage","selected-source"},{"source",window.selectedSource()}});
                if(exercise) {
                    for(auto &p:window.paragraphs) {Window::selectRange(p->text,0,0);p->native=DemoAccess::native(p->text);p->invalidate(true);}
                    exercise=false;pending=false;window.place();record({{"stage","exercise-complete"}});return;
                }''')
    # capture-mapping has the decoded GPU readback dimensions, rather than a DPR estimate.
    qt = replace(qt, '        contractMapping(image.width(),image.height());', '''
        contractMapping(image.width(),image.height());
        QJsonObject identity;
        { QMutexLocker lock(&identityMutex); identity=graphicsIdentity; }
        identity["window"]=QString::number(quintptr(&window));
        identity["surface"]=QString::number(window.winId());
        record({{"stage","resource"},{"generation",mappingGeneration},
            {"resourceGeneration",qint64(resourceGeneration.load())},
            {"buffer",QJsonArray{image.width(),image.height()}},
            {"identity",identity}});
        window.counters("resource-counters");''')
    (source / 'qt.cpp').write_text(qt)
    check = source / 'check.cpp'
    checker = replace(check.read_text(), 'int main(int argc,char **argv) {',
                      'int main(int argc,char **argv) {\n    int inputFailures=0;')
    checker = replace(checker, '        window.studyCheck(f.toObject()["id"].toString());', '''
        window.studyCheck(f.toObject()["id"].toString());
        auto tests=window.verifyInputs();
        bool inputPassed=!tests.isEmpty();
        for(auto value:tests) {
            auto test=value.toObject();inputPassed &= test["actual"]==test["expected"] ||
                test["allowed"].toArray().contains(test["actual"]);
        }
        record({{"stage","offline-input-check"},{"fixture",f.toObject()["id"]},
                {"passed",inputPassed},{"tests",tests}});
        if(!inputPassed)++inputFailures;''')
    check.write_text(replace(checker, '    return 0;', '    return inputFailures?4:0;'))
    native = (source / 'native.cpp').read_text()
    native = replace(native, '    void studyCheck(const std::string& checkpoint', NATIVE_CASES + '\n    void studyCheck(const std::string& checkpoint')
    native = replace(native, '        std::string commands,checkpoint;', '''
        std::string inputLabel;
        json inputQueue=json::array(),inputTests=json::array();size_t inputIndex=0;
        bool inputPending=false,exercise=false;
        std::string commands,checkpoint;''')
    native = replace(native, '        sk_sp<SkSurface> glSurface;int wraps=0;',
        '        sk_sp<SkSurface> glSurface;int wraps=0;uint64_t resourceGeneration=0;int observedWidth=0,observedHeight=0;')
    native = replace(native, '            require(bool(surface),"missing GPU surface");', '''
            require(bool(surface),"missing GPU surface");
            if(surface->width()!=observedWidth || surface->height()!=observedHeight) {
                ++resourceGeneration;observedWidth=surface->width();observedHeight=surface->height();
            }''')
    native = replace(native, 'const bool sampling=motionReplay && frame==2 && motionFrame<60;',
                     'const bool sampling=motionReplay && (!interactive || exercise) && frame==2 && motionFrame<60;')
    native = replace(native, '                        if(command.starts_with("checkpoint ")) {', '''
                        if(command.starts_with("inputs ")) {
                            inputLabel=command.substr(7);inputQueue=document.inputCases();
                            inputTests=json::array();inputIndex=0;
                        }
                        if(command=="exercise"){exercise=true;frame=1;}
                        if(command.starts_with("checkpoint ")) {''')
    native = native.replace('if(!interactive', 'if((!interactive || exercise)')
    native = replace(native, '            SDL_Event event;', '''
            if(!inputLabel.empty() && !inputPending && inputIndex<inputQueue.size()) {
                auto test=inputQueue[inputIndex];
                auto send=[&](json p,bool begin) {
                    if(p.is_null())return;
                    // Independent contract transform, without calling Mapping's methods.
                    auto m=queryMapping();float cs=m.displayScale/m.density;
                    float x=(24+p["x"].get<float>()*zoom)*cs;
                    float y=(24+offset+p["y"].get<float>()*zoom)*cs;
                    SDL_Event e{};e.type=begin?SDL_EVENT_MOUSE_BUTTON_DOWN:SDL_EVENT_MOUSE_MOTION;
                    if(begin){e.button.windowID=SDL_GetWindowID(window);e.button.button=SDL_BUTTON_LEFT;e.button.x=x;e.button.y=y;}
                    else {e.motion.windowID=SDL_GetWindowID(window);e.motion.state=SDL_BUTTON_LMASK;e.motion.x=x;e.motion.y=y;}
                    require(SDL_PushEvent(&e),SDL_GetError());
                };
                if(test["kind"]=="hit")send(test["point"],true);
                else {send(test["begin"],true);send(test["end"],false);}
                inputPending=true;
            }
            SDL_Event event;''')
    native = replace(native, '            if(!exposed){SDL_Delay(1);continue;}', '''
            if(inputPending) {
                auto test=inputQueue[inputIndex];int block=test["block"];
                if(test["kind"]=="hit") {
                    auto &b=document.blocks[block];
                    test["actual"]=document.selected==block?b.mapping[std::clamp(document.anchor,0,int(b.mapping.size())-1)]:-1;
                } else test["actual"]=document.selected==block?document.selectedSource():"missing layout endpoint";
                inputTests.push_back(test);inputPending=false;++inputIndex;
                document.selected=-1;document.anchor=document.selection=0;
            }
            if(!inputLabel.empty() && inputIndex==inputQueue.size()) {
                record({{"stage","input-check"},{"id",inputLabel},{"generation",mappingState.generation},{"tests",inputTests}});
                inputLabel.clear();
            }
            if(!inputLabel.empty())continue;
            if(!exposed){SDL_Delay(1);continue;}''')
    native = replace(native, '                record({{"stage","selected-source"},{"source",document.selectedSource()}});done=true;', '''
                record({{"stage","selected-source"},{"source",document.selectedSource()}});
                if(exercise){exercise=false;document.selected=-1;document.anchor=document.selection=0;record({{"stage","exercise-complete"}});}
                else done=true;''')
    native = replace(native, '            auto *canvas=surface->getCanvas();', '''
            auto properties=SDL_GetWindowProperties(window);
            auto wl=SDL_GetPointerProperty(properties,SDL_PROP_WINDOW_WAYLAND_SURFACE_POINTER,nullptr);
            record({{"stage","resource"},{"generation",mappingState.generation},
                {"resourceGeneration",resourceGeneration},{"glSurfaceWraps",wraps},
                {"buffer",{surface->width(),surface->height()}},
                {"identity",{{"window",SDL_GetWindowID(window)},{"surface",uintptr_t(wl)},
                    {"context",uintptr_t(vk?vulkan->directContext():context.get())},
                    {"device",vk?vulkan->verificationDevice():uintptr_t(gl)}}}});
            auto *canvas=surface->getCanvas();''')
    (source / 'native.cpp').write_text(native)
    header = source / 'tools/window/VulkanWindowContext.h'
    header.parent.mkdir(parents=True)
    shutil.copyfile(skia / 'tools/window/VulkanWindowContext.h', header)
    text = header.read_text()
    text = replace(text, '    bool isValid() override', '    uintptr_t verificationDevice() const { return uintptr_t(fDevice); }\n\n    bool isValid() override')
    header.write_text(text)
    cmake = source / 'CMakeLists.txt'
    cmake.write_text(cmake.read_text() + '\nif(NOT STUDY_QT)\ntarget_include_directories(skia-compare BEFORE PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}")\ntarget_include_directories(study-layout-check BEFORE PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}")\nendif()\n')
