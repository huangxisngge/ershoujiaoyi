(function ($) {
    var publishImages = []

    function showIndexTab(index, shouldScroll) {
        var tabs = $(".my_nav_tab > li")
        var panes = $(".index > .container > .row > div > .tab > .tab-content > .tab-pane")
        if (!tabs.length || !panes.length) {
            return
        }

        var selected = Math.max(0, Math.min(Number(index) || 0, panes.length - 1))
        tabs.removeClass("active").eq(selected).addClass("active")
        tabs.find("a[role='tab']").attr("aria-selected", "false")
        tabs.eq(selected).find("a[role='tab']").attr("aria-selected", "true")
        panes.removeClass("active in").eq(selected).addClass("active in")

        if (shouldScroll) {
            window.setTimeout(function () {
                var target = document.querySelector(".my_nav_tab")
                if (target) {
                    target.scrollIntoView({behavior: "smooth", block: "start"})
                }
            }, 80)
        }
    }

    function setPublishStatus(message, type) {
        $("#publishStatus")
            .text(message || "")
            .removeClass("is-error is-success")
            .toggleClass("is-error", type === "error")
            .toggleClass("is-success", type === "success")
    }

    function setSubmitting(submitting) {
        $("#publishProductButton")
            .prop("disabled", submitting)
            .text(submitting ? "正在提交..." : "提交审核")
        $(".load-bg").toggle(submitting)
        $("body").toggleClass("pon", submitting)
    }

    function loadSubcategories(categoryId) {
        var subcategory = $("#publish_subcategory")
        subcategory
            .prop("disabled", true)
            .html('<option value="">加载中...</option>')

        if (!categoryId) {
            subcategory.html('<option value="">请选择二级分类</option>')
            return
        }

        $.getJSON("/product/getCategorySecond", {cid: categoryId})
            .done(function (items) {
                var options = '<option value="">请选择二级分类</option>'
                items.forEach(function (item) {
                    options += '<option value="' + item.csid + '">' + item.csname + "</option>"
                })
                subcategory.html(options).prop("disabled", false)
            })
            .fail(function () {
                subcategory.html('<option value="">分类加载失败，请重试</option>')
                setPublishStatus("商品分类加载失败，请检查网络后重试。", "error")
            })
    }

    function renderImagePreview() {
        var container = $("#publishImagePreview").empty()
        publishImages.forEach(function (image, index) {
            var card = $("<figure class='publish-image-card'></figure>")
            card.append($("<img>").attr("src", image.src).attr("alt", image.name))
            if (index === 0) {
                card.append("<figcaption>封面</figcaption>")
            }
            card.append(
                $("<button type='button' class='publish-image-remove' aria-label='删除照片'>×</button>")
                    .attr("data-index", index)
            )
            container.append(card)
        })
    }

    function readImage(file) {
        return new Promise(function (resolve, reject) {
            var reader = new FileReader()
            reader.onload = function (event) {
                var dataUrl = event.target.result
                resolve({
                    name: file.name,
                    src: dataUrl,
                    data: dataUrl.split(",")[1] || ""
                })
            }
            reader.onerror = reject
            reader.readAsDataURL(file)
        })
    }

    function validatePublishForm() {
        var required = [
            ["#publish_category", "请选择商品一级分类。"],
            ["#publish_subcategory", "请选择商品二级分类。"],
            ["#pname", "请填写商品名称。"],
            ["#pDesc", "请填写商品描述。"],
            ["#counts", "请填写商品数量。"],
            ["#old_price", "请填写商品原价。"],
            ["#new_price", "请填写校园售价。"]
        ]

        for (var index = 0; index < required.length; index++) {
            var field = $(required[index][0])
            if (!String(field.val() || "").trim()) {
                setPublishStatus(required[index][1], "error")
                field.focus()
                return false
            }
        }

        var counts = Number($("#counts").val())
        var oldPrice = Number($("#old_price").val())
        var newPrice = Number($("#new_price").val())
        if (!Number.isInteger(counts) || counts < 1 || counts > 100) {
            setPublishStatus("商品数量必须是 1 到 100 之间的整数。", "error")
            $("#counts").focus()
            return false
        }
        if (oldPrice < 0 || newPrice <= 0) {
            setPublishStatus("商品价格填写不正确。", "error")
            return false
        }
        if (!publishImages.length) {
            setPublishStatus("请至少上传一张商品照片。", "error")
            $("#publish-images").focus()
            return false
        }
        return true
    }

    function submitProduct() {
        if (!validatePublishForm()) {
            return
        }

        setPublishStatus("正在提交商品，请稍候...", "")
        setSubmitting(true)

        var body = new URLSearchParams({
            datas: publishImages.map(function (image) {
                return image.data
            }).join("@"),
            pname: $("#pname").val().trim(),
            pDesc: $("#pDesc").val().trim(),
            counts: $("#counts").val(),
            old_price: $("#old_price").val(),
            new_price: $("#new_price").val(),
            csid: $("#publish_subcategory").val(),
            condition_level: $("#condition_level").val() || "9成新"
        })

        fetch("/product/add_product", {
            method: "POST",
            headers: {"Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
            body: body.toString()
        })
            .then(function (response) {
                return response.json().catch(function () {
                    return {error: "1", msg: "服务器返回格式错误，请稍后重试。"}
                })
            })
            .then(function (result) {
                if (String(result.error) !== "0") {
                    throw new Error(result.msg || "发布失败，请稍后重试。")
                }
                setSubmitting(false)
                setPublishStatus("发布成功，商品正在等待管理员审核。", "success")
                window.setTimeout(function () {
                    window.location.href = "/user/userInfo?tab=2"
                }, 1200)
            })
            .catch(function (error) {
                setSubmitting(false)
                setPublishStatus(error.message || "发布失败，请稍后重试。", "error")
            })
    }

    $(function () {
        if ($.fn.modal && $("#myModal_ads").length) {
            $("#myModal_ads").modal({backdrop: "static", keyboard: false, show: false})
        }

        $(".my_nav_tab a[role='tab']").on("click.homeTabs", function (event) {
            event.preventDefault()
            showIndexTab($(this).closest("li").index(), false)
        })

        var params = new URLSearchParams(window.location.search)
        if (params.get("publish") === "1") {
            showIndexTab(1, true)
        }

        $("#publish_category").on("change", function () {
            loadSubcategories($(this).val())
        })

        $("#publish-images").on("change", function () {
            var files = Array.prototype.slice.call(this.files || [])
            var remaining = 4 - publishImages.length
            if (remaining <= 0) {
                setPublishStatus("最多只能上传 4 张商品照片。", "error")
                this.value = ""
                return
            }

            var accepted = files.slice(0, remaining).filter(function (file) {
                var validType = /^image\/(jpeg|png|gif)$/.test(file.type)
                if (!validType) {
                    setPublishStatus("只支持 JPG、PNG 或 GIF 图片。", "error")
                    return false
                }
                if (file.size > 3 * 1024 * 1024) {
                    setPublishStatus("每张照片不能超过 3 MB。", "error")
                    return false
                }
                return true
            })

            Promise.all(accepted.map(readImage))
                .then(function (images) {
                    publishImages = publishImages.concat(images)
                    renderImagePreview()
                    setPublishStatus("")
                })
                .catch(function () {
                    setPublishStatus("照片读取失败，请重新选择。", "error")
                })
                .finally(function () {
                    $("#publish-images").val("")
                })
        })

        $("#publishImagePreview").on("click", ".publish-image-remove", function () {
            publishImages.splice(Number($(this).data("index")), 1)
            renderImagePreview()
        })

        $("#publishProductButton").on("click", submitProduct)
    })
})(jQuery)
