"use strict";
(Array.isArray(self["webpackChunkcinecaptions_pro_remotion"]) ? self["webpackChunkcinecaptions_pro_remotion"] : (self["webpackChunkcinecaptions_pro_remotion"] = [])).push([[1078],{

/***/ 8697
(__unused_webpack___webpack_module__, __webpack_exports__, __webpack_require__) {

__webpack_require__.r(__webpack_exports__);
/* harmony export */ __webpack_require__.d(__webpack_exports__, {
/* harmony export */   hue: () => (/* binding */ hue)
/* harmony export */ });
/* harmony import */ var _index_8p04sssx_mjs__WEBPACK_IMPORTED_MODULE_0__ = __webpack_require__(6359);
/* harmony import */ var _index_jax6y7mf_mjs__WEBPACK_IMPORTED_MODULE_1__ = __webpack_require__(2640);
/* harmony import */ var _index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__ = __webpack_require__(6787);
/* harmony import */ var _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__ = __webpack_require__(8197);
/* harmony import */ var _index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__ = __webpack_require__(4075);
/* harmony import */ var remotion__WEBPACK_IMPORTED_MODULE_5__ = __webpack_require__(3947);






// src/hue.ts

var { createEffect } = remotion__WEBPACK_IMPORTED_MODULE_5__.Internals;
var hueSchema = {
  degrees: _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .hueDegreesSchema */ .Xb
};
var resolve = (p) => ({
  degrees: p.degrees ?? _index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .DEFAULT_HUE_DEGREES */ .n7
});
var validateHueParams = (params) => {
  (0,_index_4fvp93ps_mjs__WEBPACK_IMPORTED_MODULE_4__/* .assertEffectParamsObject */ .db)(params, "Hue");
  (0,_index_wxhvgv2s_mjs__WEBPACK_IMPORTED_MODULE_3__/* .assertOptionalFiniteNumber */ .FC)(params.degrees, "degrees");
};
var hue = createEffect({
  type: "dev.remotion.effects.hue",
  label: "hue()",
  documentationLink: "https://www.remotion.dev/docs/effects/hue",
  calculateKey: (params) => {
    const r = resolve(params);
    return `hue-${r.degrees}`;
  },
  implementations: {
    ...(0,_index_vzm8em7k_mjs__WEBPACK_IMPORTED_MODULE_2__/* .createColorMatrixImplementations */ .O)("hue", (params) => {
      const { degrees } = resolve(params);
      const radians = degrees % 360 * Math.PI / 180;
      const cosine = Math.cos(radians);
      const sine = Math.sin(radians);
      return new Float32Array([
        0.213 + 0.787 * cosine - 0.213 * sine,
        0.715 - 0.715 * cosine - 0.715 * sine,
        0.072 - 0.072 * cosine + 0.928 * sine,
        0,
        0.213 - 0.213 * cosine + 0.143 * sine,
        0.715 + 0.285 * cosine + 0.14 * sine,
        0.072 - 0.072 * cosine - 0.283 * sine,
        0,
        0.213 - 0.213 * cosine - 0.787 * sine,
        0.715 - 0.715 * cosine + 0.715 * sine,
        0.072 + 0.928 * cosine + 0.072 * sine,
        0,
        0,
        0,
        degrees % 360 === 0 ? 1 : 0,
        0
      ]);
    }),
    "2d": remotion__WEBPACK_IMPORTED_MODULE_5__.Internals.createEffectImplementation({
      setup: () => null,
      apply: ({ source, target, width, height, params }) => {
        const ctx = target.getContext("2d");
        if (!ctx) {
          throw new Error("Failed to acquire 2D context for hue effect. The canvas may have been assigned a different context type.");
        }
        const r = resolve(params);
        ctx.clearRect(0, 0, width, height);
        ctx.filter = `hue-rotate(${r.degrees}deg)`;
        ctx.drawImage(source, 0, 0, width, height);
        ctx.filter = "none";
      },
      cleanup: () => {
        return;
      }
    })
  },
  schema: hueSchema,
  validateParams: validateHueParams
});



/***/ }

}]);
//# sourceMappingURL=1078.bundle.js.map