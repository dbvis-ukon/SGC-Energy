//
// interface MapTooltipProps {
//     tooltipInfo: TooltipContent | null,
// }
//
// const MapTooltip: React.FC<MapTooltipProps> = ({tooltipInfo}) => {
//     const wrapperRef = useRef<HTMLDivElement>(null);
//     const [pos, setPos] = useState<{ left: number; top: number }>({left: 0, top: 0});
//
//     // runs once, wrapper is always mounted so ref.current is guaranteed
//     useEffect(() => {
//         if (!wrapperRef.current) {
//             console.log("welp, so much for a guaranteed ref...")
//             return;
//         }
//         const parent = wrapperRef.current.offsetParent as HTMLElement | null;
//         if (!parent) return;
//
//         const parentRect = parent.getBoundingClientRect();
//         setPos({left: parentRect.width / 2, top: parentRect.height / 2});
//     }, []);
//
//     useEffect(() => {
//         if (!tooltipInfo || !wrapperRef.current) return;
//
//         const el = wrapperRef.current;
//         const parent = el.offsetParent as HTMLElement | null; // the position:relative wrapper
//         if (!parent) return;
//
//         const parentRect = parent.getBoundingClientRect();
//         const tooltipRect = el.getBoundingClientRect();
//
//         const margin = 8;
//         const cursorOffset = 12; // distance from pointer
//
//         let left = tooltipInfo.x + cursorOffset;
//         let top = tooltipInfo.y - cursorOffset;
//
//         // flip horizontally if it would overflow right edge
//         if (left + tooltipRect.width + margin > parentRect.width) {
//             left = tooltipInfo.x - tooltipRect.width;
//         }
//         // clamp so it never goes negative (overflow left edge)
//         left = Math.max(margin, left);
//
//         // flip vertically if it would overflow bottom edge
//         if (top + tooltipRect.height + margin > parentRect.height) {
//             top = tooltipInfo.y - tooltipRect.height;
//         }
//         top = Math.max(margin, top);
//
//         setPos({left, top});
//     }, [tooltipInfo]);
//
//     const visible = !!(tooltipInfo && tooltipInfo.lines && tooltipInfo.lines.length >= 1);
//
//     return (
//         <div
//             ref={wrapperRef}
//             style={{
//                 position: 'absolute',
//                 zIndex: 3000, // above the side menu and popup
//                 pointerEvents: 'none',
//                 userSelect: 'none',
//                 left: pos.left,
//                 top: pos.top,
//                 transition: 'left 0.1s ease-out, top 0.1s ease-out',
//                 visibility: visible ? 'visible' : 'hidden',
//             }}
//         >
//             {visible && (
//                 <div
//                     style={{
//                         background: 'rgba(0,0,0,0.85)',
//                         color: '#fff',
//                         padding: '6px 10px',
//                         fontSize: '12px',
//                         borderRadius: '4px',
//                         whiteSpace: 'normal',
//                         maxWidth: '300px'
//                     }}
//                 >
//                     {tooltipInfo?.title && (
//                         <div style={{fontWeight: 'bold', marginBottom: '4px'}}>
//                             {tooltipInfo.title}
//                         </div>
//                     )}
//                     {tooltipInfo?.lines?.map(({label, value}, i) => (
//                         <div key={i} style={{
//                             display: 'grid',
//                             gridTemplateColumns: '1fr auto',
//                             gap: '8px',
//                             alignItems: 'start',
//                             marginBottom: '4px',
//                         }}>
//                             <span style={{textAlign: 'left', overflowWrap: 'break-word'}}>{label}</span>
//                             <span
//                                 style={{
//                                     textAlign: 'right',
//                                     whiteSpace: 'nowrap',
//                                     overflow: 'hidden',
//                                     textOverflow: 'ellipsis',
//                                     maxWidth: '160px',
//                                 }}
//                                 title={value}
//                             >
//                                 {value}
//                             </span>
//                         </div>
//                     ))}
//                 </div>
//             )}
//         </div>
//     );
// };
// export default MapTooltip;