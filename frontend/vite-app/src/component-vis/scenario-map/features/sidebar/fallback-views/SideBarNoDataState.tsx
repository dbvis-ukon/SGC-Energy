import {Empty} from "antd";


const SideBarNoDataState = () => {


    return (
        <>
            <div className="mt-6"
                 style={{display: "flex", alignItems: "center", flexDirection: "column"}}
            >
                <Empty
                    image={Empty.PRESENTED_IMAGE_SIMPLE}
                    description={
                        <span style={{fontSize: 40, color: "white"}}>
                            No data
                        </span>
                    }
                />
            </div>
        </>)

}

export default SideBarNoDataState;

