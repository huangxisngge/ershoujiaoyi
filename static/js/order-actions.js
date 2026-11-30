(function () {
    "use strict";

    function showResult(message, isError) {
        if (window.zlalert) {
            if (isError) {
                zlalert.alertError(message);
            } else {
                zlalert.alertSuccess(message, function () {
                    window.location.reload();
                });
            }
            return;
        }
        window.alert(message);
        if (!isError) window.location.reload();
    }

    document.addEventListener("DOMContentLoaded", function () {
        document.querySelectorAll(".confirm-order").forEach(function (button) {
            button.addEventListener("click", function () {
                button.disabled = true;
                fetch("/user/confirmOrder", {
                    method: "POST",
                    headers: {"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
                    body: new URLSearchParams({order_id: button.getAttribute("data-order-id")})
                }).then(function (response) {
                    return response.json().then(function (body) {
                        return {ok: response.ok, body: body};
                    });
                }).then(function (result) {
                    if (!result.ok || Number(result.body.status) !== 200) {
                        throw new Error(result.body.msg || "确认失败");
                    }
                    showResult(
                        result.body.completed
                            ? "买卖双方均已确认，交易已完成。"
                            : "你的确认已经提交，等待对方确认交易。",
                        false
                    );
                }).catch(function (error) {
                    button.disabled = false;
                    showResult(error.message || "确认失败，请稍后重试。", true);
                });
            });
        });

        document.querySelectorAll(".cancel-order").forEach(function (button) {
            button.addEventListener("click", function () {
                function cancelOrder() {
                    button.disabled = true;
                    fetch("/product/cancelOrder", {
                        method: "POST",
                        headers: {"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
                        body: new URLSearchParams({
                            order_id: button.getAttribute("data-order-id"),
                            reason: "买卖双方协商取消线下交易"
                        })
                    }).then(function (response) {
                        return response.json();
                    }).then(function (result) {
                        if (String(result.error) !== "0") {
                            throw new Error(result.msg || "取消订单失败");
                        }
                        showResult("订单已取消，库存和双方消息已同步更新。", false);
                    }).catch(function (error) {
                        button.disabled = false;
                        showResult(error.message || "取消订单失败，请稍后重试。", true);
                    });
                }

                if (window.zlalert) {
                    zlalert.alertConfirm({
                        title: "取消订单",
                        confirmText: "确认取消",
                        msg: "取消后商品库存会恢复，并通知交易另一方。",
                        confirmCallback: cancelOrder
                    });
                } else if (window.confirm("确定取消这笔订单吗？")) {
                    cancelOrder();
                }
            });
        });
    });
})();
