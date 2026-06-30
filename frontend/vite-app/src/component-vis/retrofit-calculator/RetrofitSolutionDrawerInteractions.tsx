import React, {useEffect, useState} from "react";

import '../retrofit-calculator/retrofit.css';
import {RightOutlined} from "@ant-design/icons";
import {TabNode} from "flexlayout-react";


interface RetrofitSelectorProps {
    useSider: boolean;
    openDrawer: boolean;
    setOpenDrawer: (open: boolean) => void;
    layoutRef: React.RefObject<HTMLDivElement | null>;
    currNode: TabNode;
}

const RetrofitSolutionDrawerHandle: React.FC<RetrofitSelectorProps> = (
    {
        currNode,
        layoutRef,
        useSider,
        openDrawer,
        setOpenDrawer,
    }: RetrofitSelectorProps
) => {

    const [stripBounds, setStripBounds] = useState({ top: 0, left: 0, height: 0 });
    useEffect(() => {
        const el = layoutRef.current;
        if (!el) return;

        const update = () => {
            const rect = el.getBoundingClientRect();
            setStripBounds({
                top: rect.top,
                left: rect.left,
                height: currNode.getRect().height,
            });
        };

        update();
        const observer = new ResizeObserver(update);
        observer.observe(el);
        return () => observer.disconnect();
    }, [layoutRef, currNode]);


    return (
        <>
            {!useSider && !openDrawer && (
                    <>
                        <div
                            className="swipe-open-strip"
                            onClick={() => setOpenDrawer(true)}
                            style={{
                                position: 'fixed',
                                backgroundColor: 'transparent',
                                left: stripBounds.left,
                                top: stripBounds.top,
                                height: stripBounds.height,
                                zIndex: 1000,
                                width: 16,
                                cursor: 'pointer',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                            }}
                        >
                            <RightOutlined className="swipe-arrow" style={{ fontSize: '10px', color: '#000' }} />
                        </div>
                    </>
                )
            }
        </>
    )
};


export default RetrofitSolutionDrawerHandle;