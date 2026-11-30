"use strict";
(Array.isArray(self["webpackChunkcinecaptions_pro_remotion"]) ? self["webpackChunkcinecaptions_pro_remotion"] : (self["webpackChunkcinecaptions_pro_remotion"] = [])).push([[6300],{

/***/ 6300
(__unused_webpack___webpack_module__, __webpack_exports__, __webpack_require__) {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   brightness: () => (/* binding */ brightness)
/* harmony export */ });
/* harmony import */ var _index_8p04sssx_mjs__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(6359);
/* harmony import */ var _index_jax6y7mf_mjs__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(2640);
/* harmony import */ var _index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__ = __webpack_require__(6787);
/* harmony import */ var _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__ = __webpack_require__(8197);
/* harmony import */ var _index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__ = __webpack_require__(4075);
/* harmony import */ var remotion__WEBPACK_IMPORTED_MODULE_5__ = __webpack_require__(3947);






// src/brightness.ts

var { createEffect } = remotion__WEBPACK_IMPORTED_MODULE_5__.Internals;
var brightnessSchema = {
  amount: _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .brightnessAmountSchema */ .J
};
var resolve = (p) => ({
  amount: p.amount ?? _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .DEFAULT_BRIGHTNESS_AMOUNT */ .$j
});
var validateBrightnessParams = (params) => {
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__/* .assertEffectParamsObject */ .db)(params, "Brightness");
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertOptionalFiniteNumber */ .FC)(params.amount, "amount");
  const { amount } = resolve(params);
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .validateSignedUnitInterval */ .cz)(amount, "amount");
};
var brightness = createEffect({
  type: "dev.remotion.effects.brightness",
  label: "brightness()",
  documentationLink: "https://www.remotion.dev/docs/effects/brightness",
  calculateKey: (params) => {
    const r = resolve(params);
    return `brightness-${r.amount}`;
  },
  implementations: {
    ...(0,_index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__/* .createColorMatrixImplementations */ .O)("brightness", (params) => {
      const { amount } = resolve(params);
      const offset = Math.round(amount * 255);
      return new Float32Array([
        1,
        0,
        0,
        offset,
        0,
        1,
        0,
        offset,
        0,
        0,
        1,
        offset,
        1,
        1,
        amount === 0 ? 1 : 0,
        0
      ]);
    }),
    "2d": remotion__WEBPACK_IMPORTED_MODULE_5__.Internals.createEffectImplementation({
      setup: () => null,
      apply: ({ source, target, width, height, params }) => {
        const ctx = target.getContext("2d");
        if (!ctx) {
          throw new Error("Failed to acquire 2D context for brightness effect. The canvas may have been assigned a different context type.");
        }
        const r = resolve(params);
        ctx.clearRect(0, 0, width, height);
        ctx.drawImage(source, 0, 0, width, height);
        if (r.amount === 0) {
          return;
        }
        const imageData = ctx.getImageData(0, 0, width, height);
        const delta = Math.round(r.amount * 255);
        const { data } = imageData;
        for (let i = 0;i < data.length; i += 4) {
          data[i] = (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .clampColorChannel */ .Oj)(data[i] + delta);
          data[i + 1] = (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .clampColorChannel */ .Oj)(data[i + 1] + delta);
          data[i + 2] = (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .clampColorChannel */ .Oj)(data[i + 2] + delta);
        }
        ctx.putImageData(imageData, 0, 0);
      },
      cleanup: () => {
        return;
      }
    })
  },
  schema: brightnessSchema,
  validateParams: validateBrightnessParams
});



/***/ }

}]);
//# sourceMappingURL=6300.bundle.js.map