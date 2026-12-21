// 使用千分位和固定的两位小数，便于核对金额。
export const moneyFormat = { minimumFractionDigits: 2, maximumFractionDigits: 2 };
const amount = new Intl.NumberFormat("zh-CN", moneyFormat);
export const money = (value) => "¥" + amount.format(value);

// 订单时间使用空格分隔，只显示到分钟。
export const orderTime = (value) => value.replace("T", " ").slice(0, 16);
