// 金额统一显示为两位小数。
export const money = (value) => "¥" + Number(value).toFixed(2);

// 订单时间使用空格分隔，只显示到分钟。
export const orderTime = (value) => value.replace("T", " ").slice(0, 16);
