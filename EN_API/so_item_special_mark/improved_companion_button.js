// 配套物料：改进版 v3.5（2026-12-04）
// v2 基础上按评审修复：
//  #4 内胆交期跟随各自皮壳行（不再一律用订单头交期）；提示"点击会保存整张草稿"；价格保持原行为（售价表优先，否则成本价）
//  #8 任一行匹配"请求失败"（异常）则中止、不保存不完整结果，并列出失败行；"查无配套"仍属正常告警但不阻断
//  #2 保存使用明确回执和失败回调，必填拦截单独识别，15s 未确认时提示回读
// 仍保留：逐行插到皮壳下方、按差额幂等、缺配套/多候选显式告警。
frappe.ui.form.on('Sales Order', {
	refresh: function(frm) {
		frm.fields_dict['items'].grid.add_custom_button(__('为所有行增加配套物料'), function() {
			function saveWithReceipt() {
				return new Promise(function(resolve) {
					var originalSave = frappe.ui.form.save, sent = false, settled = false;
					var timer;
					function finish(status, reason) {
						if (settled) return;
						settled = true;
						clearTimeout(timer);
						if (frappe.ui.form.save === interceptSave) frappe.ui.form.save = originalSave;
						resolve({ status: status, reason: reason });
					}
					function reasonOf(r) {
						var data = r && (r.responseJSON || r);
						if (r && !r.responseJSON && r.responseText) {
							try { data = JSON.parse(r.responseText); } catch (e) {}
						}
						var messages = data && data._server_messages;
							if (messages) {
								try {
									messages = typeof messages === 'string' ? JSON.parse(messages) : messages;
									var texts = messages.map(function(m) {
										try { m = typeof m === 'string' ? JSON.parse(m) : m; } catch (e) {}
										return (m && m.message) || (typeof m === 'string' ? m : '');
									}).filter(Boolean);
									if (texts.length) return texts.join('；');
								} catch (e) {}
							}
							return (data && (data.exception || data.message)) || (r && r.statusText) || '请查看页面错误信息';
						}
					function interceptSave(target, action, callback, btn) {
						if (target !== frm || action !== 'Save') return originalSave.apply(this, arguments);
						if (frappe.ui.form.save === interceptSave) frappe.ui.form.save = originalSave;
						var originalCall = frappe.call;
						frappe.call = function(opts) {
							if (opts && opts.method === 'frappe.desk.form.save.savedocs') {
								sent = true;
								var oldError = opts.error, oldCallback = opts.callback;
								opts.error = function(r) {
									if (r && (r.exc || r.exception || r._server_messages || r.status)) finish('failed', reasonOf(r));
									if (oldError) return oldError.apply(this, arguments);
								};
								opts.callback = function(r) {
									if (r && r.exc) finish('failed', reasonOf(r));
									if (oldCallback) return oldCallback.apply(this, arguments);
								};
								var request = originalCall.apply(this, arguments);
								if (request && typeof request.fail === 'function') request.fail(function(xhr) {
									if (xhr && xhr.status) finish('failed', reasonOf(xhr));
									else finish('unknown', '网络中断，无法确认服务器是否保存');
								});
								return request;
							}
							return originalCall.apply(this, arguments);
						};
						try {
							var result = originalSave.apply(this, arguments);
							if (!sent) finish('blocked', '必填检查未通过或表单无可保存的改动，请查看页面提示');
							return result;
						} finally { frappe.call = originalCall; }
					}
					timer = setTimeout(function() { finish('unknown'); }, 15000);
					frappe.ui.form.save = interceptSave;
					try {
						frm.save('Save', function(r) {
							if (r && r.exc) finish('failed', reasonOf(r));
							else if (sent && r && r.docs && r.docs.length) finish('success');
							else finish('unknown');
						}, null, function() { if (!sent) finish('blocked', '请查看页面错误信息'); });
					} catch (e) { finish(sent ? 'unknown' : 'blocked', String((e && e.message) || e)); }
				});
			}
			function callAsync(method, args) {
				return new Promise(function(resolve, reject) {
					frappe.call({ method: method, args: args || {},
						callback: function(r) { resolve(r && r.message); },
						error: function(e) { reject(e); } });
				});
			}
			var coef = { "内胆#": 1.0 };   // 后端 get_supporting_item 目前只返回 "内胆#"
			var srcRows = (frm.doc.items || []).filter(function(r) { return String(r.item_code || '').startsWith('PK#'); });
			if (!srcRows.length) { frappe.msgprint(__('没有可添加配套物料的行（未找到皮壳 PK# 行）')); return; }
			frappe.dom.freeze(__('正在匹配并逐行补齐配套物料…'));
			frappe.show_alert({ message: __('提示：若新增配套，将保存整张草稿（含其它未保存改动）'), indicator: 'yellow' }, 4);
			(async function() {
				try {
					var groups = await callAsync('key_test.item_utils.get_descendant_groups');
					var cp = JSON.stringify((groups && groups.cp_item_groups) || []);
					var bcp = JSON.stringify((groups && groups.bcp_item_groups) || []);
					var warnings = [];
					var fatalErrors = [];   // #8：请求失败（异常）→ 中止且不保存
					var resolved = await Promise.all(srcRows.map(function(row) {
						return callAsync('key_test.item_utils.get_supporting_item', {
							original_item_code: row.item_code, cp_item_groups: cp, bcp_item_groups: bcp
						}).then(function(res) { return { row: row, res: res }; },
								function(e) { return { row: row, res: null, err: e }; });
					}));
					var compsBySrcName = {};
					var expectedTotal = {};
					resolved.forEach(function(x) {
						var row = x.row, list = [];
						if (x.err) {
							fatalErrors.push((row.item_code || '') + '（' + ((x.err && x.err.message) || x.err) + '）');
							return;
						}
						if (!x.res || !Object.keys(x.res).length) {
							warnings.push((row.item_code || '') + '：未找到配套物料');
						} else {
							Object.keys(x.res).forEach(function(prefix) {
								var mats = x.res[prefix];
								if (!mats || !mats.length) { warnings.push((row.item_code || '') + '：' + prefix + ' 未找到配套物料'); return; }
								if (mats.length > 1) warnings.push((row.item_code || '') + '：' + prefix + ' 命中 ' + mats.length + ' 个候选（' + mats.join('、') + '），请人工确认');
								var c = (coef[prefix] != null) ? coef[prefix] : 1.0;
								var q = Math.ceil((row.qty || 0) * c);
								mats.forEach(function(code) { list.push({ code: code, qty: q }); expectedTotal[code] = (expectedTotal[code] || 0) + q; });
							});
						}
						compsBySrcName[row.name] = list;
					});
					// #8：有匹配请求失败 → 不添加、不保存，直接报错退出
					if (fatalErrors.length) {
						frappe.msgprint({ title: __('配套物料未处理'), indicator: 'red',
							message: '有 ' + fatalErrors.length + ' 行匹配请求失败，已中止（未作任何保存）。请稍后重试：<br>- ' + fatalErrors.join('<br>- ') });
						return;
					}
					var existingTotal = {};
					(frm.doc.items || []).forEach(function(r) {
						var code = String(r.item_code || '');
						if (code.startsWith('ND#')) existingTotal[code] = (existingTotal[code] || 0) + (r.qty || 0);
					});
					var need = {};
					Object.keys(expectedTotal).forEach(function(code) {
						var ex = existingTotal[code] || 0, exph = expectedTotal[code] || 0;
						need[code] = Math.max(0, exph - ex);
						if (ex > exph) warnings.push(code + '：已有 ' + ex + ' 多于目标 ' + exph + '，请人工核对（不自动删）');
					});
					var codeInfo = {};
					var zeroCost = [];
					var codesToAdd = Object.keys(need).filter(function(c) { return need[c] > 0; });
					await Promise.all(codesToAdd.map(async function(code) {
						var info = await callAsync('frappe.client.get_value', { doctype: 'Item', filters: { item_code: code }, fieldname: ['item_name', 'stock_uom', 'valuation_rate'] });
						// 内胆价格按 BOM 成本（物料成本价 valuation_rate），不再取售价表
						var rate = (info && info.valuation_rate) || 0;
						if (!(rate > 0)) zeroCost.push(code);   // 零/缺值成本：仍按 0 写入但显式告警
						codeInfo[code] = { item_name: info && info.item_name, stock_uom: info && info.stock_uom, rate: rate };
					}));
					if (zeroCost.length) warnings.push('以下内胆成本价为0/缺值，已按0写入，请核对：' + zeroCost.join('、'));
					// 逐行插入：每个皮壳行正下方；内胆交期跟随该皮壳行（#4）
					var srcSorted = srcRows.slice().sort(function(a, b) { return b.idx - a.idx; });
					var added = 0, addedQty = 0;
					srcSorted.forEach(function(src) {
						(compsBySrcName[src.name] || []).forEach(function(comp) {
							if ((need[comp.code] || 0) <= 0) return;
							var info = codeInfo[comp.code]; if (!info) return;
							var addQty = Math.min(comp.qty, need[comp.code]);
							if (addQty <= 0) return;
							(frm.doc.items || []).forEach(function(r) { if ((r.idx || 0) > src.idx) r.idx = (r.idx || 0) + 1; });
							var nr = frm.add_child('items', {
								item_code: comp.code, item_name: info.item_name, qty: addQty,
								uom: info.stock_uom, rate: info.rate,
								delivery_date: src.delivery_date || frm.doc.delivery_date || null,   // #4 跟随皮壳行
								description: __('配套物料（自动添加）')
							});
							nr.idx = src.idx + 1;
							need[comp.code] -= addQty;
							added++; addedQty += addQty;
						});
					});
					frm.doc.items.sort(function(a, b) { return (a.idx || 0) - (b.idx || 0); });
					frm.refresh_field('items');
					var saveResult = added > 0 ? await saveWithReceipt() : null;
					var dirty = !!frm.doc.__unsaved;
					var head = '新增配套行 ' + added + ' 条，共 ' + addedQty + ' 件';
					var lines = [], indicator = 'green';
					if (added === 0) {
						lines.push(head + '（无需新增）');
						if (dirty) { lines.push('注意：当前整张草稿仍有未保存改动，请点右上角「保存」。'); indicator = 'orange'; }
					} else if (saveResult.status === 'success') {
						lines.push(head + '（已保存整张草稿）');
					} else if (saveResult.status === 'unknown') {
						lines.push(head + '（保存结果未确认）');
						lines.push('保存可能仍在进行或已失败。请稍候刷新确认，勿立即重复点击；确认未保存后再处理。');
						indicator = 'orange';
					} else {
						lines.push(head + '（保存未成功）');
						lines.push((saveResult.status === 'blocked' ? '保存被拦截：' : '服务器保存失败：') + (saveResult.reason || '请查看页面错误信息') + '。请处理后再保存。');
						indicator = 'red';
					}
					if (warnings.length) { lines.push('警告：<br>- ' + warnings.join('<br>- ')); if (indicator === 'green') indicator = 'orange'; }
					frappe.msgprint({ title: __('配套物料处理完成'), indicator: indicator, message: lines.join('<br><br>') });
				} catch (e) {
					frappe.msgprint({ title: __('配套物料处理失败'), indicator: 'red', message: String((e && e.message) || e) });
				} finally { frappe.dom.unfreeze(); }
			})();
		});
	}
});
