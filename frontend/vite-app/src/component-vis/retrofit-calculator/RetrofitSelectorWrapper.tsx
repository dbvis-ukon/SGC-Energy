import React, {useEffect } from 'react';
import { Button, Drawer, Grid, Layout } from 'antd';
import {MenuFoldOutlined } from '@ant-design/icons';
import {useTranslationContext} from "../../translation-handler-context/translation-context.tsx";

const { useBreakpoint } = Grid;
const { Sider } = Layout;



interface RetrofitSelectorWrapperProps {
    children: React.ReactNode;
    width: number;
    openDrawer: boolean;
    setOpenDrawer: (openDrawer: boolean) => void;
    setUseSider: (useSider: boolean) => void;
}

/**
 * Renders children inside an Ant Design Sider on xl+ screens.
 * Below threshold, it collapses into a Drawer.
 */

export const RetrofitSelectorWrapper: React.FC<RetrofitSelectorWrapperProps> = ({
                                                                          children,
                                                                          width,
                                                                          openDrawer,
                                                                          setOpenDrawer,
                                                                          setUseSider
}) => {
    const { t, tl } = useTranslationContext()
    const screens = useBreakpoint();

    const useSider: boolean = screens.xl === true;

    useEffect(() => {
        if (useSider) setOpenDrawer(false);
        setUseSider(useSider);
    }, [useSider]);


    const SharedHeader = (
        <div
            style={{
                padding: '16px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                borderBottom: '1px solid #f0f0f0',
            }}
        >
            <span style={{ fontWeight: 600, fontSize: 14 }}>
                {t(tl.retroFitSelector.build_data)}
            </span>
            {!useSider && (
                <Button
                    type="text"
                    icon={<MenuFoldOutlined />}
                    onClick={() => setOpenDrawer(false)}
                    size="small"
                />
            )}
        </div>
    );

    // ── Wide screens: fixed Ant Design Sider ────────────────────────────
    if (useSider) {
        return (
            <Sider
                width={width}
                style={{
                    background: '#fff',
                    borderRight: '1px solid #f0f0f0',
                    overflow: 'auto',
                    height: '100vh',
                    position: 'sticky',
                    top: 0,
                    left: 0,
                }}
            >
                {SharedHeader}
                <div style={{ padding: 0 }}>{children}</div>
            </Sider>
        );
    }

    // ── Narrow screens: floating toggle button + Drawer ──────────────────
    return (
        <>
            <Drawer
                open={openDrawer}
                placement="left"
                onClose={() => setOpenDrawer(false)}
                size={width}
                closable={false}
                getContainer={false}
                mask={false}
                rootStyle={{
                    boxShadow: openDrawer
                        ? 'rgba(0, 0, 0, 0.08) 6px 0px 16px 0px, rgba(0, 0, 0, 0.12) 3px 0px 6px -4px'
                        : "none",
                    transitionProperty: 'box-shadow',
                    transitionDelay: openDrawer ? '0.25s' : '0s',
                    height: 'inherit',
                    width: width,
                }}
                styles={{
                    body: { padding: 0 },
                    header: { display: 'none' },
                    wrapper: {
                        width: width,
                        height: '100%',
                        boxShadow: 'none',
                        position: 'absolute',
                        top: 0,
                        bottom: 0,
                    },
                }}
            >
                <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
                    <div style={{ position: 'sticky', top: 0, zIndex: 1, background: '#fff' }}>
                        {SharedHeader}
                    </div>
                    <div style={{ padding: 0, paddingRight: 16, flex: 1, overflow: 'auto' }}>
                        {children}
                    </div>
                </div>
            </Drawer>
        </>
    );
};

export default RetrofitSelectorWrapper;
