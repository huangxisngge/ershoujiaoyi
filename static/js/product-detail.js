(function () {
    "use strict";

    document.addEventListener("DOMContentLoaded", function () {
    var thumbnails = document.querySelectorAll(".gallery-thumbnail");
    var mainImage = document.getElementById("galleryMainImage");
    var zoom = document.getElementById("zoom");

    thumbnails.forEach(function (thumbnail) {
        thumbnail.addEventListener("click", function () {
            var source = thumbnail.getAttribute("data-gallery-src");
            if (!source || !mainImage) return;
            mainImage.src = source;
            if (zoom) zoom.href = source;
            thumbnails.forEach(function (item) {
                item.classList.remove("is-active");
            });
            thumbnail.classList.add("is-active");
        });
    });

    var countInput = document.getElementById("count");
    document.querySelectorAll("[data-qty-step]").forEach(function (button) {
        button.addEventListener("click", function () {
            if (!countInput) return;
            var current = parseInt(countInput.value, 10) || 1;
            var step = parseInt(button.getAttribute("data-qty-step"), 10);
            var note = document.querySelector(".quantity-note");
            var maximum = note ? parseInt(note.textContent.replace(/\D/g, ""), 10) : 99;
            countInput.value = Math.max(1, Math.min(maximum || 1, current + step));
        });
    });

    document.querySelectorAll("[href^='#']").forEach(function (link) {
        link.addEventListener("click", function (event) {
            var target = document.querySelector(link.getAttribute("href"));
            if (target) {
                event.preventDefault();
                target.scrollIntoView({ behavior: "smooth", block: "start" });
            }
        });
    });

    function showActionFeedback(message, isError) {
        var feedback = document.getElementById("productActionFeedback");
        if (!feedback) return;
        feedback.textContent = message;
        feedback.classList.toggle("is-error", Boolean(isError));
        feedback.classList.add("is-visible");
    }

    var addButton = document.getElementById("addCart");
    if (addButton) {
        addButton.addEventListener("click", function () {
            if (addButton.getAttribute("data-logged-in") !== "1") {
                var loginTrigger = document.querySelector(".open_loginUI");
                if (loginTrigger) loginTrigger.click();
                return;
            }

            var quantity = Math.max(1, parseInt(countInput && countInput.value, 10) || 1);
            var stock = parseInt(addButton.getAttribute("data-stock"), 10) || 0;
            if (quantity > stock) {
                showActionFeedback("购买数量不能超过当前库存。", true);
                return;
            }

            addButton.disabled = true;
            addButton.value = "正在加入...";
            fetch("/product/addCart", {
                method: "POST",
                headers: {"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
                body: new URLSearchParams({
                    pid: addButton.getAttribute("data-product-id"),
                    count: String(quantity)
                })
            }).then(function (response) {
                return response.json();
            }).then(function (result) {
                if (String(result.status) !== "200") {
                    throw new Error(result.msg || "加入购物车失败");
                }

                var cartCount = document.querySelector(".apple-cart span:last-child");
                if (cartCount) {
                    cartCount.textContent = String((parseInt(cartCount.textContent, 10) || 0) + quantity);
                }
                var stockNote = document.querySelector(".quantity-note");
                var remaining = Math.max(0, stock - quantity);
                addButton.setAttribute("data-stock", String(remaining));
                if (stockNote) stockNote.textContent = "库存 " + remaining + " 件";
                showActionFeedback("已加入购物车，可前往购物车查看。", false);
                addButton.value = "已加入购物车";
                setTimeout(function () {
                    addButton.disabled = false;
                    addButton.value = "加入购物车";
                }, 1400);
            }).catch(function (error) {
                addButton.disabled = false;
                addButton.value = "加入购物车";
                showActionFeedback(error.message || "加入购物车失败，请稍后重试。", true);
            });
        });
    }

    var buyButton = document.getElementById("buyNow");
    if (buyButton) {
        buyButton.addEventListener("click", function () {
            if (buyButton.getAttribute("data-logged-in") !== "1") {
                var loginTrigger = document.querySelector(".open_loginUI");
                if (loginTrigger) loginTrigger.click();
                return;
            }

            var quantity = Math.max(1, parseInt(countInput && countInput.value, 10) || 1);
            var stock = parseInt(buyButton.getAttribute("data-stock"), 10) || 0;
            if (quantity > stock) {
                showActionFeedback("购买数量不能超过当前库存。", true);
                return;
            }

            buyButton.disabled = true;
            buyButton.textContent = "正在创建订单...";
            fetch("/product/buy_now", {
                method: "POST",
                headers: {"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
                body: new URLSearchParams({
                    pid: buyButton.getAttribute("data-product-id"),
                    count: String(quantity)
                })
            }).then(function (response) {
                return response.json().then(function (body) {
                    return {ok: response.ok, body: body};
                });
            }).then(function (result) {
                if (!result.ok || Number(result.body.status) !== 200) {
                    throw new Error(result.body.msg || "创建订单失败");
                }
                showActionFeedback("订单已创建，正在前往订单页面...", false);
                window.location.href = "/user/showOrder?oid=" + encodeURIComponent(result.body.oid);
            }).catch(function (error) {
                buyButton.disabled = false;
                buyButton.textContent = "确认交易";
                showActionFeedback(error.message || "创建订单失败，请稍后重试。", true);
            });
        });
    }

    var messageDialog = document.getElementById("messageSellerDialog");
    var messageBackdrop = document.getElementById("messageSellerBackdrop");
    var contactSeller = document.querySelector(".contact-seller");
    var chatThread = document.getElementById("chatThread");
    var chatInput = document.getElementById("messageSellerContent");
    var chatStatus = document.getElementById("messageSellerStatus");
    var chatForm = document.getElementById("messageSellerForm");
    var chatSend = document.getElementById("messageSellerSend");
    var threadUrl = messageDialog ? messageDialog.getAttribute("data-thread-url") : "";
    var peerId = messageDialog ? messageDialog.getAttribute("data-peer-id") : "";
    var peerName = messageDialog ? messageDialog.getAttribute("data-peer-name") : "卖家";
    var peerAvatar = messageDialog ? messageDialog.getAttribute("data-peer-avatar") : "";
    var chatPollTimer = null;

    function pad(value) {
        return value < 10 ? "0" + value : "" + value;
    }

    function formatNow() {
        var now = new Date();
        return pad(now.getMonth() + 1) + "-" + pad(now.getDate()) + " " +
            pad(now.getHours()) + ":" + pad(now.getMinutes());
    }

    function scrollThreadToBottom() {
        if (chatThread) chatThread.scrollTop = chatThread.scrollHeight;
    }

    function buildBubble(message) {
        var row = document.createElement("div");
        row.className = "chat-msg" + (message.mine ? " mine" : "");
        if (!message.mine) {
            var avatar = document.createElement("img");
            avatar.className = "chat-msg-avatar";
            avatar.src = peerAvatar;
            avatar.alt = peerName;
            row.appendChild(avatar);
        }
        var body = document.createElement("div");
        body.className = "chat-msg-body";
        var bubble = document.createElement("div");
        bubble.className = "chat-bubble";
        bubble.textContent = message.content;
        body.appendChild(bubble);
        if (message.time) {
            var time = document.createElement("span");
            time.className = "chat-msg-time";
            time.textContent = message.time;
            body.appendChild(time);
        }
        row.appendChild(body);
        return row;
    }

    function renderThread(messages) {
        if (!chatThread) return;
        chatThread.innerHTML = "";
        if (!messages || !messages.length) {
            var empty = document.createElement("p");
            empty.className = "chat-empty";
            empty.textContent = "还没有消息，先和卖家打个招呼吧。";
            chatThread.appendChild(empty);
            return;
        }
        messages.forEach(function (message) {
            chatThread.appendChild(buildBubble(message));
        });
        scrollThreadToBottom();
    }

    function loadThread() {
        if (!threadUrl || !peerId) return;
        fetch(threadUrl + "?peer_id=" + encodeURIComponent(peerId), {
            headers: {"Accept": "application/json"}
        }).then(function (response) {
            return response.json();
        }).then(function (body) {
            if (!body || Number(body.status) !== 200) {
                throw new Error((body && body.msg) || "加载会话失败");
            }
            renderThread(body.messages);
        }).catch(function (error) {
            if (chatThread && chatThread.querySelector(".chat-empty")) {
                chatThread.querySelector(".chat-empty").textContent = error.message || "加载会话失败";
            }
        });
    }

    function stopChatPolling() {
        if (chatPollTimer) {
            clearInterval(chatPollTimer);
            chatPollTimer = null;
        }
    }

    function closeMessageDialog() {
        if (!messageDialog) return;
        messageDialog.classList.remove("is-open");
        messageDialog.setAttribute("aria-hidden", "true");
        if (messageBackdrop) messageBackdrop.classList.remove("is-open");
        document.body.classList.remove("message-dialog-open");
        stopChatPolling();
    }

    function openMessageDialog() {
        if (!contactSeller || !messageDialog) return;
        if (contactSeller.getAttribute("data-logged-in") !== "1") {
            var loginTrigger = document.querySelector(".open_loginUI");
            if (loginTrigger) loginTrigger.click();
            return;
        }
        messageDialog.classList.add("is-open");
        messageDialog.setAttribute("aria-hidden", "false");
        if (messageBackdrop) messageBackdrop.classList.add("is-open");
        document.body.classList.add("message-dialog-open");
        if (chatStatus) chatStatus.textContent = "";
        if (chatThread) {
            chatThread.innerHTML = "";
            var loading = document.createElement("p");
            loading.className = "chat-empty";
            loading.textContent = "正在加载会话…";
            chatThread.appendChild(loading);
        }
        loadThread();
        stopChatPolling();
        chatPollTimer = setInterval(loadThread, 4000);
        setTimeout(function () {
            if (chatInput) chatInput.focus();
        }, 120);
    }

    if (contactSeller) {
        contactSeller.addEventListener("click", openMessageDialog);
    }
    var chatClose = document.getElementById("messageSellerClose");
    if (chatClose) chatClose.addEventListener("click", closeMessageDialog);
    if (messageBackdrop) messageBackdrop.addEventListener("click", closeMessageDialog);
    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") closeMessageDialog();
    });

    if (chatForm) {
        chatForm.addEventListener("submit", function (event) {
            event.preventDefault();
            var content = chatInput ? chatInput.value.trim() : "";
            if (content.length < 2) {
                if (chatStatus) chatStatus.textContent = "请至少输入 2 个字符。";
                if (chatInput) chatInput.focus();
                return;
            }
            if (chatSend) {
                chatSend.disabled = true;
                chatSend.textContent = "发送中…";
            }
            if (chatStatus) chatStatus.textContent = "";
            fetch("/product/message_seller", {
                method: "POST",
                headers: {"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
                body: new URLSearchParams(new FormData(chatForm))
            }).then(function (response) {
                return response.json().then(function (body) {
                    return {ok: response.ok, body: body};
                });
            }).then(function (result) {
                if (!result.ok || Number(result.body.status) !== 200) {
                    throw new Error(result.body.msg || "消息发送失败");
                }
                if (chatInput) chatInput.value = "";
                if (chatThread) {
                    var empty = chatThread.querySelector(".chat-empty");
                    if (empty) empty.remove();
                    chatThread.appendChild(buildBubble({
                        content: content,
                        mine: true,
                        time: formatNow()
                    }));
                    scrollThreadToBottom();
                }
                setTimeout(loadThread, 600);
            }).catch(function (error) {
                if (chatStatus) chatStatus.textContent = error.message || "消息发送失败";
            }).finally(function () {
                if (chatSend) {
                    chatSend.disabled = false;
                    chatSend.textContent = "发送";
                }
            });
        });

        if (chatInput) {
            chatInput.addEventListener("keydown", function (event) {
                if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    if (chatForm.requestSubmit) {
                        chatForm.requestSubmit();
                    } else {
                        chatForm.dispatchEvent(new Event("submit", {cancelable: true}));
                    }
                }
            });
        }
    }

    document.querySelectorAll(".productBuyPanel .myLove").forEach(function (button) {
        button.addEventListener("click", function () {
            setTimeout(function () {
                var active = button.classList.contains("do_myLove");
                if (button.classList.contains("product-secondary-action")) {
                    button.textContent = active ? "已收藏" : "收藏商品";
                } else if (button.classList.contains("product-favorite")) {
                    button.textContent = active ? "♥" : "♡";
                }
            }, 350);
        });
    });
    });
})();
