(function () {
    "use strict";

    document.addEventListener("DOMContentLoaded", function () {
        document.querySelectorAll(".message-reply-form").forEach(function (form) {
            form.addEventListener("submit", function (event) {
                event.preventDefault();
                var input = form.querySelector('input[name="content"]');
                var button = form.querySelector('button[type="submit"]');
                var content = input ? input.value.trim() : "";
                var status = form.querySelector(".message-reply-status");
                if (!status) {
                    status = document.createElement("span");
                    status.className = "message-reply-status";
                    form.appendChild(status);
                }
                status.classList.remove("is-error");
                if (content.length < 2) {
                    status.textContent = "请至少输入 2 个字符。";
                    status.classList.add("is-error");
                    if (input) input.focus();
                    return;
                }
                if (button) {
                    button.disabled = true;
                    button.textContent = "发送中…";
                }
                fetch(form.getAttribute("action"), {
                    method: "POST",
                    headers: {"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
                    body: new URLSearchParams(new FormData(form))
                }).then(function (response) {
                    return response.json().then(function (body) {
                        return {ok: response.ok, body: body};
                    });
                }).then(function (result) {
                    if (!result.ok || Number(result.body.status) !== 200) {
                        throw new Error(result.body.msg || "回复失败");
                    }
                    if (input) input.value = "";
                    status.textContent = "已回复";
                    setTimeout(function () {
                        status.textContent = "";
                    }, 2500);
                }).catch(function (error) {
                    status.textContent = error.message || "回复失败";
                    status.classList.add("is-error");
                }).finally(function () {
                    if (button) {
                        button.disabled = false;
                        button.textContent = "回复";
                    }
                });
            });
        });
    });
})();
