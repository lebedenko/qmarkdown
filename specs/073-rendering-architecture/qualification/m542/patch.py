"""Insert before original M5.36 lines. Preimage checked by prepare()."""

import os

from . import HERE

HL = "hl/src/"
AQ = "aq/src/backend/drm/"
POINTS = {
    HL + "protocols/core/Compositor.cpp": {
        90: 'pid_t peer542=0; wl_client_get_credentials(m_client,&peer542,nullptr,nullptr); T542("SURF",unsigned(peer542),wl_resource_get_id(m_resource->resource()),PTR542(this),PTR542(m_client));',
        99: 'T542("ATCH",PTR542(this),uint64_t(buffer?wl_resource_get_id(buffer):0));',
        134: 'T542("CMIT",PTR542(this),PTR542(m_pending.buffer.m_buffer.get()),m_pending.presentationFeedbacks.size());',
        201: 'T542("ENQU",PTR542(this),PTR542(state.get()));',
        302: 'T542("DEST",PTR542(this));',
        614: 'T542("SCHD",PTR542(this),PTR542(state.get()));',
        672: 'T542("APLY",PTR542(this),PTR542(&state),PTR542(state.buffer.m_buffer.get()),PTR542(m_content.get()));',
        843: 'T542("DRAW",PTR542(this),PTR542(m_content.get()),PTR542(batch),direct,discarded);',
    },
    HL + "protocols/types/SurfaceStateQueue.cpp": {
        11: 'T542("DROP",PTR542(state.get()));',
        27: 'T542("DROP",PTR542(it->get()));',
        102: 'T542("MRGE",PTR542(front.get()),PTR542(next->get()));',
    },
    HL + "protocols/PresentationTime.hpp": {
        75: 'T542("CAPT",PTR542(this),PTR542(buffer.get()));'
    },
    HL + "protocols/PresentationTime.cpp": {
        41: 'T542("FREE",PTR542(this),m_done);',
        59: 'T542("SYNC",PTR542(this),wl_resource_get_id(r->getResource()->resource()),PTR542(data->m_monitor->m_output.get()));',
        82: """T542("KIND",PTR542(this),data->m_tearing,data->m_zeroCopy,data->m_vrr,uint64_t(data->m_monitor && data->m_monitor->m_output && data->m_monitor->m_output->vrrCapable),uint64_t(m_resource->version()),reportedFlags);
T542("SEND",PTR542(this),PAIR542(tv_sec,when.tv_sec),PAIR542(when.tv_nsec,refreshNs),seq,flags,PTR542(data.get()));""",
        85: '{ T542("DISC",PTR542(this)); m_resource->sendDiscarded(); }',
        93: 'T542("DISC",PTR542(this));',
        137: 'T542("FBRQ",PTR542(SURFACE.get()),id,PTR542(RESOURCE.get()),PTR542(CLIENT));',
        144: 'T542("CTRL",commitID,presented);',
        174: 'T542("QUEU",PTR542(data.get()));',
        178: 'T542("CTAG",commitID,tearing,vrr);',
        251: 'T542("MOVE",PTR542(this),PTR542(data.get()),PTR542(surface.get()),PTR542(surface->m_content.get()));',
        261: """T542("SAMP",PTR542(this),PTR542(data.get()),PTR542(surface.get()),PTR542(surface->m_content.get()),direct);
for (const auto& f542 : data->m_feedbacks) if (f542) { T542("MEMB",PTR542(data.get()),PTR542(f542.get())); }""",
        265: 'T542("FALL",PTR542(this));',
        269: 'T542("BTAG",PTR542(this),tearing,vrr);',
        280: 'T542("ROUT",PTR542(this),PTR542(data.get()));',
        274: 'T542("DONE",PTR542(this),presented,PAIR542(when.tv_sec,when.tv_nsec),refresh,seq,flags);',
    },
    HL + "output/OutputCommitCoordinator.cpp": {
        31: 'T542("CONN",PTR542(generation.get()),PTR542(attached),uint64_t(table!=nullptr));',
        39: 'T542("DRAW",0,0,PTR542(batch.get()),PTR542(generation.get()));',
        50: 'T542("PRIM",PTR542(batch.get()),PTR542(batch->primary.lock().get()),PTR542(output->state->state().buffer.get()));',
        64: 'T542("WHEN",PTR542(batch.get()),PAIR542(terminal.when.tv_sec,terminal.when.tv_nsec),PAIR542(when.tv_sec,when.tv_nsec),terminal.flags,flags,terminal.seq,uint32_t(terminal.refresh));',
        70: 'T542("TRYH",handle,PTR542(batch.get()),PTR542(attached),uint64_t(options!=nullptr),PTR542(generation.get()));',
        71: 'T542("RCPT",handle,receipt.publicID,uint32_t(receipt.error));',
        164: 'T542("ASYN",SUBMISSION.id,uint32_t(SUBMISSION.error));',
        217: 'T542("HRES",result.id,uint32_t(result.status));',
        202: 'T542("RETR",PTR542(frame.batch.get()));',
    },
    HL + "output/PresentationAttempts.hpp": {
        22: 'T542("BEGN",serial,PTR542(generation),PTR542(output));',
        26: 'T542("RSLV",key,receipt.publicID,uint32_t(receipt.error));',
        39: 'if(event) { T542("RECV",key,event->publicID,uint32_t(event->end),PTR542(event->output)); }',
        45: 'T542("SAVE",key);',
        53: 'T542("CALL",key);',
        54: 'T542("BACK",key);',
        57: 'T542("DTCH",PTR542(generation));',
    },
    AQ + "Ownership.hpp": {
        44: 'T542("RSRV",key,handle,PTR542(output));',
        48: 'T542("RJCT",key);',
        53: 'T542("BIND",key,PTR542(slot),token,id);',
        80: 'T542("RETI",key,owner.handle,PTR542(owner.output),owner.id,uint32_t(terminal.end),PAIR542(terminal.when.tv_sec,terminal.when.tv_nsec),terminal.seq);',
        95: 'T542("FLSH",notice.owner.handle,notice.terminal.publicID,uint32_t(notice.terminal.end));',
    },
    AQ + "DRM.cpp": {
        74: 'T542("SUBM",handle,PTR542(output),uint64_t(options!=nullptr));',
        499: '{ T542("CNCL",PTR542(slot.get()),slot->pendingFlip.id.value_or(uintptr_t{0})); tracking.retire(tracking.lookup(slot.get(), slot->pendingFlip.id.value_or(uintptr_t{0}))); }',
        557: 'T542("RSLT",data->registration,data->flipID,PTR542(slot.get()),result.request->id,SUBMITTED,current,uint32_t(result.status));',
        1443: 'T542("PREV",PTR542(this),id,pendingFlip.id.value_or(uintptr_t{0}));',
        1458: 'T542("ARMD",PTR542(this),id,token,commitID,async,resultReady);',
        1470: 'T542("DISA",PTR542(this),id,pendingFlip.id.value_or(uintptr_t{0}));',
        1481: 'T542("RAWE",crtc_id,PTR542(data),tv_sec,tv_usec,seq);',
        1491: 'T542("FLIP",crtcID,flipID,sec,usec,seq,PTR542(CRTC.get()));',
        1492: 'T542("STAL",crtcID,flipID);',
        1499: 'T542("ERLY",crtcID,flipID);',
        1513: 'T542("LOOK",key,PTR542(CRTC.get()),flipID,COMMIT_ID);',
        1569: 'T542("EVNT",key,flipID,uint32_t(CONNECTOR->refresh),flags,ASYNC,event.presented,uint64_t(gpuDriver()==AQ_BACKEND_GPU_DRIVER_NVIDIA));',
        2251: 'T542("CMFB",registration,PTR542(data.mainFB.get()),PTR542(crtc.get()));',
        2564: 'T542("BLIT",PTR542(STATE.buffer.get()),PTR542(NEW_BUFFER.get()));',
        2815: 'T542("BLIT",PTR542(STATE.buffer.get()),PTR542(NEWAQBUF.get()));',
        2851: 'T542("BLIT",PTR542(STATE.buffer.get()),PTR542(NEWAQBUF.get()));',
        2940: 'T542("LINE",registration,PTR542(STATE.buffer.get()),PTR542(data.mainFB.get()),uint64_t(primary),uint64_t(acquiredModesetBuffer));',
        3284: 'T542("LINE",registration,PTR542(STATE.buffer.get()),PTR542(data.mainFB.get()),1,uint64_t(mgpuAcquired));',
    },
    AQ + "impl/Atomic.cpp": {
        127: 'W542("WIOC",commitID,uint32_t(RET),flags);',
        290: 'T542("PLAN",PTR542(data.mainFB.get()),data.mainFB->id,PTR542(connector->crtc.get()),connector->crtc->id,PTR542(data.mainFB->buffer.lock().get()));',
        368: """const auto ret542 = drmModeAtomicCommit(backend->gpu->fd, req, flagssss, rc<void*>(FLIPID));
T542("SIOC",FLIPID,uint32_t(ret542),flagssss);
if (auto ret = ret542; ret) {""",
    },
    AQ + "impl/Legacy.cpp": {
        138: """const int ret542=drmModePageFlip(connector->backend->gpu->fd, connector->crtc->id, mainFB ? mainFB->id : -1, data.flags, rc<void*>(FLIPID));
T542("LIOC",FLIPID,uint32_t(ret542),data.flags);
if (int ret=ret542; ret) {""",
    },
    AQ + "AsyncCommit.cpp": {
        85: 'W542("WORK",registration,flipID,commitID,RESULT.submitted,uint32_t(RESULT.error));'
    },
}


def patch(root):
    (root / "trace.h").write_bytes((HERE / "trace.h").read_bytes())
    for name, points in POINTS.items():
        path = root / name
        lines = path.read_text().splitlines(True)
        for number, code in sorted(points.items(), reverse=True):
            i = number - 1
            replace = code.startswith(
                ("const auto ret542", "const int ret542", "{ T542")
            )
            indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
            lines[i : i + replace] = (
                [f"#line {10000 + number * 4}\n"]
                + [indent + s + "\n" for s in code.splitlines()]
                + [f"#line {number + replace}\n"]
            )
        include = os.path.relpath(root / "trace.h", path.parent)
        path.write_text(f'#include "{include}"\n#line 1\n' + "".join(lines))
