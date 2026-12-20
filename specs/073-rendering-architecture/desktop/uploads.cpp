// Linux diagnostic executable only. Intercept Qt Quick's two QtGui entry points.
#include <QScopedValueRollback>
#include <rhi/qrhi.h>
#include <atomic>
#include <dlfcn.h>
std::atomic<long long> requests{}, requestedBytes{};
static thread_local bool nested = false;

void QRhiResourceUpdateBatch::uploadTexture(QRhiTexture *texture, const QImage &image) {
    using Call = void (*)(QRhiResourceUpdateBatch *, QRhiTexture *, const QImage &);
    static auto call = reinterpret_cast<Call>(
        dlsym(RTLD_NEXT, "_ZN23QRhiResourceUpdateBatch13uploadTextureEP11QRhiTextureRK6QImage"));
    if (!nested) {
        ++requests;
        requestedBytes += image.sizeInBytes();
    }
    QScopedValueRollback guard(nested, true);
    call(this, texture, image);
}

void QRhiResourceUpdateBatch::uploadTexture(QRhiTexture *texture,
                                            const QRhiTextureUploadDescription &desc) {
    using Call = void (*)(QRhiResourceUpdateBatch *, QRhiTexture *, const QRhiTextureUploadDescription &);
    static auto call = reinterpret_cast<Call>(dlsym(
        RTLD_NEXT,
        "_ZN23QRhiResourceUpdateBatch13uploadTextureEP11QRhiTextureRK28QRhiTextureUploadDescription"));
    if (!nested) {
        ++requests;
        for (auto i = desc.cbeginEntries(); i != desc.cendEntries(); ++i) {
            auto sub = i->description();
            auto image = sub.image();
            auto size = sub.sourceSize().isEmpty() ? image.size() : sub.sourceSize();
            requestedBytes += image.isNull() ? sub.data().size()
                                             : qint64(size.width()) * size.height() * image.depth() / 8;
        }
    }
    QScopedValueRollback guard(nested, true);
    call(this, texture, desc);
}
