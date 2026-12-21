    void publicationLifecycle()
    {
        QStringList events;
        QQmlEngine engine;
        QQuickWindow window;
        window.resize(480, 640);
        QQmlComponent c(&engine);
        c.setData("import QMarkdown\nMarkdownReader { width:480; height:640 }", QUrl());
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(c.create()));
        QVERIFY(root);
        root->setParentItem(window.contentItem());
        auto s = root->findChild<DocumentSurface *>();
        QVERIFY(s);
        s->coalesced = true;
        s->policy = DocumentSurface::Every;
        s->parentItem()->setProperty("markdown", workload(10240, false));
        window.show();
        QTRY_VERIFY(s->complete() && s->exact() && !s->snapshot()->prefetch);
        s->trace = [&](const char *name, quint64) { events << QString::fromLatin1(name); };

        // Seed a covered sync so worker speed cannot race the timer assertions.
        auto seed = [&] {
            s->motionReader = root.get();
            s->coveredEpoch = s->epoch.load() - 1;
            s->motionRequest = s->requestedGeneration();
            s->paintedGeneration = s->composed = s->motionRequest - 1;
            ++s->publication;
            s->publishUpdate();
        };
        seed();
        QVERIFY(s->pendingId);
        const auto timer = s->fallback.timerId();
        seed();
        QCOMPARE(s->fallback.timerId(), timer);
        QCOMPARE(s->pendingId, s->publication);
        QVERIFY(events.contains("replace"));
        s->tracedUpdate("selection");
        QVERIFY(events.contains("selection"));
        QVERIFY(s->pendingId);
        s->stopMotion();
        QVERIFY(!s->pendingId);
        QVERIFY(events.contains("flush"));
        seed();
        s->correction(0);
        QVERIFY(!s->pendingId);
        seed();
        s->scroll(root.get());
        QVERIFY(events.contains("take"));
        QVERIFY(!s->pendingId);
        QTRY_VERIFY(!s->ticket);
        seed();
        window.sceneGraphInvalidated();
        QTRY_VERIFY(!s->pendingId);
        QVERIFY(events.contains("cancel"));
        seed();
        root->setVisible(false);
        QVERIFY(!s->pendingId);
        root->setVisible(true);
        QTRY_VERIFY(s->complete() && s->exact());
        // Simulate a stalled animation source while the GUI timer can run.
        QVERIFY(QObject::disconnect(&window, &QQuickWindow::afterAnimating, s, nullptr));
        events.clear();
        seed();
        QVERIFY(s->pendingId && s->fallback.isActive());
        QCOMPARE(s->fallback.timerType(), Qt::PreciseTimer);
        const auto delay = s->fallback.interval();
        QVERIFY(delay > 0);
        QElapsedTimer elapsed;
        elapsed.start();
        QTRY_VERIFY(events.contains("fallback"));
        QVERIFY(elapsed.elapsed() >= delay);
        QVERIFY(!s->pendingId && !s->fallback.isActive());
        QVERIFY(events.contains("flush"));
        QTRY_COMPARE(s->paintedPublication, s->publication);
        seed();
        QVERIFY(s->pendingId);
        root->setParentItem(nullptr);
        QVERIFY(!s->pendingId);
        events.clear();
        {
            DocumentSurface detached;
            detached.trace = s->trace;
            detached.pendingId = 1;
            detached.fallback.start(17);
        }
        QVERIFY(events.contains("cancel"));
    }
