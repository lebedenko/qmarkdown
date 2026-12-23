"""Pinned M5.37 client line insertions; leave its stdout protocol intact."""

import m537


def source():
    lines = (m537.HERE / "client.c").read_text().splitlines(True)
    lines[122] = lines[122].replace(
        "wp_presentation_feedback(presentation, surface)", "proxy"
    )
    for line, code in sorted(
        {
            2: '#include "trace.h"\n#define ID(x) wl_proxy_get_id((struct wl_proxy*)(x))',
            61: 'T542("COUT",ID(fb),ID(out));',
            73: 'T542("PRES",ID(fb),PAIR542(hi,lo),PAIR542(ns,refresh),PAIR542(sh,sl),flags);',
            79: 'T542("CDIS",ID(fb));',
            91: 'T542("CSRF",ID(surface),generation+1);',
            96: 'T542("EMPT",ID(surface));',
            117: 'T542("BUFF",ID(surface),ID(buffer),i+1);',
            122: """struct wp_presentation_feedback *proxy=wp_presentation_feedback(presentation,surface);
      T542("CREQ",ID(surface),ID(proxy),i+1,id);""",
            136: 'T542("CCMT",ID(surface),i+1);',
            140: 'T542("WDRA",ID(surface));',
            141: 'T542("CLOS",1);',
            152: 'T542("CEND",ID(surface));',
            169: 'fprintf(stderr,"%d\\n",getpid()); T542("OPEN",ID(monitor));',
            177: 'T542("CLOS",1);',
        }.items(),
        reverse=True,
    ):
        lines.insert(line - 1, code + "\n")
    return "".join(lines)
