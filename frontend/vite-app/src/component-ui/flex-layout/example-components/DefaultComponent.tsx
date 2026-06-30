import React from "react";

interface DefaultWidgetProps {
    message: String; // Define the type of the parameter you want to pass
}

const DefaultWidget: React.FC<DefaultWidgetProps> = ({ message }) => {


    return (
        <div>Content for {message}</div>
    );
}

export default DefaultWidget;