"""Opt in only when generating the dedicated probe adapters."""
from instrument import replace


PACK_ROWS = '''            QByteArray bytes;
            for(int row=0;row<image.height();++row)
                bytes.append(reinterpret_cast<const char *>(image.constScanLine(row)),image.width()*4);
'''


def instrument(path):
    code = '#include <QCryptographicHash>\n#include <QFile>\n' + path.read_text()
    code = replace(code, 'class Paragraph final', '''
static QString rasterDirectory;
class Paragraph final''')
    code = replace(code, 'const QString output=args[4];', '''
    const QString output=args[4];
    if(args.contains("--scale-live") && args[2]=="document") rasterDirectory=output;''')
    code = replace(code, 'paragraphs.push_back(std::move(p));', '''
            p->probe=!rasterDirectory.isEmpty() && paragraphs.size()==1;
            paragraphs.push_back(std::move(p));''')
    code = replace(code, 'bool forceRaster = true;', '''
    bool forceRaster = true, probe = false;
    QJsonObject raster;
    quint64 captured = 0;
    QJsonArray selection() const {
        return {text.selectionStart(),text.selectionEnd()};
    }
    void receipt(QString name) {
        if(!probe || raster.isEmpty()) qFatal("missing raster");
        record({{"stage","raster-capture"},{"name",name},{"resource",raster},
                {"selection",selection()},{"retained",captured==uploads},
                {"sceneGeneration",qint64(resourceGeneration.load())}});
        captured=uploads;
    }''')
    code = replace(code, 'if (native && old)', '''
        if(probe && (native || rule)) qFatal("wrong raster path");
        if (native && old)''')
    code = replace(code, 'if (bounds.isEmpty()) { delete old;', 'if (bounds.isEmpty()) { raster={}; delete old;')
    code = replace(code, 'if(old && !forceRaster', '''
        if(probe) {
            raster["geometry"]=QJsonArray{scene.x(),scene.y(),width(),height()};
            raster["origin"]=QJsonArray{origin.x(),origin.y()};
            raster["phase"]=QJsonArray{phase.x(),phase.y()};
            raster["fraction"]=QJsonArray{phase.x()-std::floor(phase.x()),phase.y()-std::floor(phase.y())};
            raster["target"]=QJsonArray{target.x(),target.y(),target.width(),target.height()};
            raster["dpr"]=dpr;
            raster["zoom"]=zoom;
        }
        if(old && !forceRaster''')
    code = replace(code, 'auto *node = new QSGSimpleTextureNode;', '''
        if(probe) {
''' + PACK_ROWS + '''            QString file="block-1-"+QString::number(paints+1)+".rgba";
            QFile stream(rasterDirectory+"/"+file);
            if(image.isNull() || !stream.open(QIODevice::NewOnly|QIODevice::WriteOnly)
               || stream.write(bytes)!=bytes.size() || !stream.flush()) qFatal("raster write failed");
            raster["block"]=1;
            raster["file"]=file;
            raster["format"]="RGBA8888_Premultiplied";
            raster["size"]=QJsonArray{pixels.width(),pixels.height()};
            raster["sha256"]=QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex());
            raster["paintSelection"]=selection();
        }
        auto *node = new QSGSimpleTextureNode;''')
    code = replace(code, '++paints; ++uploads; ++resourceGeneration;', '''
        ++paints; ++uploads; ++resourceGeneration;
        if(probe) {
            if(!node->texture()) qFatal("missing texture");
            raster["paints"]=qint64(paints);
            raster["uploads"]=qint64(uploads);
            raster["generation"]=qint64(resourceGeneration.load());
            record({{"stage","raster-paint"},{"resource",raster}});
        }''')
    code = replace(code, 'auto image=window.grabWindow();', '''
        auto image=window.grabWindow();
        if(!rasterDirectory.isEmpty()) window.paragraphs.at(1)->receipt(name);''')
    path.write_text(code)
