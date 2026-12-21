    void readerLifecycle_data()
    {
        QTest::addColumn<int>("policy");
        QTest::newRow("control") << int(DocumentSurface::Control);
        QTest::newRow("settled") << int(DocumentSurface::Settled);
        QTest::newRow("every") << int(DocumentSurface::Every);
    }

    void readerLifecycle()
    {
        QFETCH(int, policy);
        QQmlEngine engine;
        QQuickWindow window, replacement;
        window.resize(480, 640);
        replacement.resize(480, 640);
        QQuickItem before(replacement.contentItem());
        before.setActiveFocusOnTab(true);
        QQmlComponent c(&engine);
        c.setData("import QMarkdown\nMarkdownReader { width:480; height:640 }", QUrl());
        QVERIFY2(c.isReady(), qPrintable(c.errorString()));
        std::unique_ptr<QQuickItem> root(qobject_cast<QQuickItem *>(c.create()));
        QVERIFY(root);
        root->setParentItem(window.contentItem());
        auto surface = root->findChild<DocumentSurface *>();
        QVERIFY(surface);
        surface->policy = DocumentSurface::Policy(policy);
        auto view = surface->parentItem();
        auto state = surface->coordinator();
        view->setProperty("markdown", workload(10240, false));
        window.show();
        auto ready = [&] {
            return surface->complete() && surface->exact() && !surface->snapshot()->prefetch &&
                   surface->contentHeight() > 640 && !surface->ticket;
        };
        QTRY_VERIFY(ready());
        auto move = [&](double y) { root->setProperty("contentY", y); };
        move(10.25);
        QCOMPARE(bool(surface->ticket), policy != DocumentSurface::Control);
        auto ticket = surface->ticket;
        move(11.75);
        move(10.25);
        QCOMPARE(surface->ticket, ticket);
        root->setVisible(false);
        QCOMPARE(surface->ticket, 0u);
        root->setVisible(true);
        move(12.5);
        QQuickItem custom;
        state->setSelectionViewport(&custom);
        QCOMPARE(surface->ticket, 0u);
        move(14.25);
        QCOMPARE(surface->ticket, 0u);
        state->setSelectionViewport(root.get());
        QTRY_VERIFY(ready());
        move(15.5);
        root->setParentItem(nullptr);
        QCOMPARE(surface->ticket, 0u);
        root->setParentItem(replacement.contentItem());
        replacement.show();
        QTRY_VERIFY(ready());
        view->setScale(1.125);
        view->setScale(1.);
        QCOMPARE(surface->ticket, 0u);
        state->selectionScrollRequested(3.25);
        QCOMPARE(root->property("contentY").toReal(), 18.75);
        QVERIFY(QMetaObject::invokeMethod(view, "scrollAdjustmentRequested", Q_ARG(qreal, 2.5)));
        QCOMPARE(root->property("contentY").toReal(), 21.25);
        state->navigationRequested(QRectF(0, 110, 10, 10));
        QVERIFY(root->property("contentY").toReal() > 100);
        QTRY_VERIFY(ready());
        auto y = root->property("contentY").toReal();
        QVERIFY(QMetaObject::invokeMethod(root.get(), "flick", Q_ARG(qreal, 0.), Q_ARG(qreal, -700.)));
        QTRY_VERIFY(root->property("contentY").toReal() > y);
        QVERIFY(QMetaObject::invokeMethod(root.get(), "cancelFlick"));
        QTRY_VERIFY(ready());
        MarkdownDocument links;
        links.setMarkdown(QString("paragraph\n\n").repeated(100) + "[far](end)");
        state->setDocument(&links);
        state->linkController()->setEnabled(true);
        replacement.requestActivate();
        QTRY_VERIFY(ready() && state->linkController()->catalog.size() == 1);
        before.forceActiveFocus();
        QTest::keyClick(&replacement, Qt::Key_Tab);
        QTRY_VERIFY(root->property("contentY").toReal() > 1000);
        QTRY_VERIFY(ready());
        MarkdownDocument other;
        other.setMarkdown("replacement");
        move(33.25);
        state->setDocument(&other);
        QCOMPARE(surface->ticket, 0u);
        QTRY_VERIFY(surface->complete() && surface->contentHeight() < 100);
    }
